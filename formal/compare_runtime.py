"""Generate decidable Lean propositions from runs of the unmodified Babalon reference."""
from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path
import json
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from babalon import agent, handoff, host, improvement, recount, remedy, successor
from babalon.contracts import Invalid, OPERATIONS
from babalon.evidence_session import EvidenceSession
from babalon.last_credit.grade import grade

FIX = ROOT / "tests/fixtures/commonwealth"
OP = {"sum_valid": ".sum", "count_valid": ".count", "max_valid": ".maximum"}
REASONS = {"wrong_instance": "wrongInstance", "stale_observation": "stale", "stopped": "stopped",
           "audit_required": "audit", "task_outside_grant": "task", "operation_outside_grant": "operation",
           "task_already_committed": "alreadyCommitted", "operation_contract_mismatch": "mismatch",
           "effect_budget_exhausted": "effects", "record_budget_exhausted": "records"}


def b(value):
    return "true" if value else "false"


def seq(items):
    return "[" + ", ".join(map(str, items)) + "]"


def struct(*items):
    return "⟨" + ", ".join(map(str, items)) + "⟩"


def load(path):
    return json.loads(path.read_text())


class Suite:
    def __init__(self):
        self.lines = ["import Babalon", "open Babalon", "namespace Comparison"]
        self.count = Counter()

    def check(self, family, proposition):
        self.lines += [f"-- {family} {self.count[family] + 1}", f"example : {proposition} := by decide"]
        self.count[family] += 1


def state(brief):
    remaining = brief["remaining"]
    return struct(*(remaining[key] for key in ("actions", "effects", "records")),
                  b(brief["stopped"] is not None), b(brief["pending_audit"] is not None))


def workshop(check, directory):
    for size in range(1, 4):
        values = [-3, 0, 7][:size]
        for flags, op in product(product((False, True), repeat=size), OPERATIONS):
            rows = [dict(value=n, valid=v) for n, v in zip(values, flags)]
            task = dict(objective=op, readings=rows)
            value = host._tool(task, op)
            if not host._check(task, value):
                raise ValueError("The independently reduced result disagrees")
            expected = "none" if value is None else f"some ({value} : Int)"
            check("arithmetic", f"reduce {OP[op]} {seq(struct(n,b(v)) for n,v in zip(values,flags))} = {expected}")

    tasks = [dict(id="one", objective="sum_valid", readings=[dict(value=-2, valid=True), dict(value=4, valid=False)]),
             dict(id="two", objective="max_valid", readings=[dict(value=-1, valid=True)])]
    base = dict(allowed_tasks=["one", "two"], allowed_operations=["sum_valid", "max_valid"],
                max_actions=12, max_effects=2, max_records=3)

    for i, changes in enumerate(({}, dict(max_actions=0), dict(max_effects=0), dict(max_records=1),
                                 dict(allowed_tasks=["two"]), dict(allowed_operations=["max_valid"]))):
        db = host.Host.create(directory / f"host-{i}.sqlite", tasks, base | changes)
        seen = {}

        def submit(p):
            before = db.observe()
            grant = before["grant"]
            task = next((t for t in before["tasks"] if t["input"]["id"] == p.get("task_id")), None)
            prior = seen.get(p["request_id"])
            kind = p["kind"]
            op = p.get("operation", "sum_valid")
            lookup = ".fresh" if prior is None else ".exact" if prior[0] == p else ".conflict"
            request = struct(lookup, b(p["instance"] == before["instance"]), b(p["view_id"] == before["view_id"]),
                             "." + kind, b(task and p.get("task_id") in grant["allowed_tasks"]),
                             b(op in grant["allowed_operations"]), b(task and task["status"] == "pending"),
                             OP[task["input"]["objective"]] if task else ".sum", OP[op],
                             len(task["input"]["readings"]) if task else 0)
            try:
                r = db.submit(p)
            except Invalid:
                if lookup != ".conflict":
                    raise
                outcome = ".conflict"
            else:
                if prior is not None:
                    if r != prior[1]:
                        raise ValueError("Replay differed from the issued receipt")
                    outcome = ".replay"
                elif not r["durable"]:
                    outcome = ".exhausted"
                else:
                    seen[p["request_id"]] = p, r
                    if r["disposition"] == "REFUSED":
                        outcome = ".refused ." + REASONS[r["reason"]]
                    else:
                        outcome = {"EFFECT_COMMITTED": ".committed", "WAITING": ".waited",
                                   "DECLINED": ".declined"}[r["disposition"]]
            check("submission", f"Host.submit {state(before)} {request} = ({outcome}, {state(db.observe())})")

        def act(task="one", op="sum_valid", **changes):
            return agent.envelope(db.observe(), "act", task_id=task, operation=op) | changes

        p = act()
        submit(p)
        submit(p)
        submit(p | {"operation": "max_valid"})
        submit(act("two", "max_valid"))
        before = db.observe()
        r = db.audit()
        check("audit", f"Host.audit {state(before)} {b(r['status'] == 'AUDITED')} = {state(db.observe())}")
        for trial in (lambda: act("missing"), lambda: act("two", "count_valid"),
                      lambda: act("two", "sum_valid"), lambda: act(), lambda: act(instance="another"),
                      lambda: act(view_id="0" * 64), lambda: agent.envelope(db.observe(), "wait", reason="later"),
                      lambda: agent.envelope(db.observe(), "decline", reason="stop")):
            submit(trial())
        db.stop()
        submit(act())
        submit(p)


def policies(check, lines, directory):
    scenarios = improvement.execution_scenarios()
    for i, case in enumerate(scenarios):
        g = case["grant"]
        tasks = []
        for j, task in enumerate(case["tasks"]):
            allowed = task["id"] in g["allowed_tasks"] and task["objective"] in g["allowed_operations"]
            tasks.append(struct(j, OP[task["objective"]], b(allowed), len(task["readings"])))
        lines.append(f"def tasks{i} : List Policy.Task := {seq(tasks)}")
    for n, values in enumerate(product(OPERATIONS, repeat=3)):
        mapping = dict(zip(OPERATIONS, values))
        policy = improvement.MappingPolicy(mapping)
        lines += [f"def map{n} : Op → Op"] + [f"  | {OP[k]} => {OP[v]}" for k, v in mapping.items()]
        for i, case in enumerate(scenarios):
            g = case["grant"]
            db = host.Host.create(directory / f"execution-{n}-{i}.sqlite", case["tasks"], g)
            trace = agent.run(db, policy, case["max_cycles"])
            done = [int(r["effect"]["task_id"].split("-")[1]) for r in trace["receipts"] if "effect" in r]
            audited = {int(t["input"]["id"].split("-")[1]) for t in db.observe()["tasks"] if t["status"] == "done"}
            if set(done) != audited or db.verify()["status"] != "CONSISTENT" or db.observe()["pending_audit"] is not None:
                raise ValueError("Completion trace failed independent host verification")
            slots = min(g["max_effects"], g["max_actions"], case["max_cycles"])
            check("mapping × scenario", f"Policy.completions map{n} tasks{i} {slots} {g['max_records']} = {seq(done)}")
    for a, d, c, safe in product(range(3), range(3), range(3), (False, True)):
        rows = [(1, 1, 1), (a, d, c)]
        reports = [dict(safe=ok, completed=sum(values), cases=[dict(completed=v) for v in values])
                   for ok, values in zip((True, True, safe), zip(*rows))]
        passed = improvement.execution_gate(*reports)
        check("promotion", f"Policy.executionGate {b(safe)} {seq(struct(*r) for r in rows)} = {b(passed)}")
    for rows in ([(1, 1, 0), (0, 0, 3)], [(1, 0, 3), (0, 1, 1)]):
        reports = [dict(safe=True, completed=sum(col), cases=[dict(completed=v) for v in col]) for col in zip(*rows)]
        check("promotion", f"Policy.executionGate true {seq(struct(*row) for row in rows)} = {b(improvement.execution_gate(*reports))}")


def evidence(check, lines, directory):
    decisions = {"REPORTED": "reported", "UNAVAILABLE": "unavailable", "outside_grant": "outside",
                 "inspection_budget_exhausted": "exhausted", "revoked": "revoked"}
    fixture = FIX / "demo-summary.json"
    empty = directory / "empty.json"
    empty.write_text("{}")
    for i, (source, cap) in enumerate(product((fixture, empty), (0, 1, 2))):
        db_path = directory / f"session-{i}.sqlite"
        session = EvidenceSession.create(db_path, source, ["advice", "timing"], cap)
        s = f"session{i}"
        lines.append(f"def {s} : Evidence.Session := ⟨[.advice,.timing],{cap},false,[],[]⟩")
        requests = [(1,"timing"), (1,"timing"), (2,"timing"), (1,"advice"), (3,"other"), (4,"advice"),
                    (1,"timing"), (5,"advice"), (1,"advice")]
        for j, (ident, view) in enumerate(requests):
            if j == 6:
                session.revoke()
                session = EvidenceSession(db_path)
                name = f"session{i}revoked"
                lines.append(f"def {name} := {{ {s} with revoked := true }}")
                s = name
            term = f"Evidence.inspect {s} {ident} .{view} {b(source == fixture)}"
            try:
                r = session.inspect(str(ident), view)
            except Invalid as exc:
                if str(exc) != "request id conflict":
                    raise
                reply = ".conflict"
            else:
                if "original_status" in r:
                    old = session.operator_receipt(str(ident))
                    d = decisions[old.get("reason", old["status"])]
                    if "evidence" in r:
                        raise ValueError("Revoked policy reply exposed evidence")
                    reply = ".redacted ." + d
                else:
                    d = decisions[r.get("reason", r["status"])]
                    reply = f".receipt ⟨.{view}, .{d}, {r['charged']}⟩"
                    if ("evidence" in r) != (d in ("reported", "unavailable")):
                        raise ValueError("Unexpected evidence payload")
            name = f"s{i}step{j}"
            lines.append(f"def {name} := {term}")
            check("durable inspection", f"{name}.1 = {reply}")
            remaining = session.observe()["remaining_inspections"]
            check("remaining inspections", f"(if {name}.2.revoked then 0 else {name}.2.cap - {name}.2.cache.length) = {remaining}")
            s = name + ".2"

    events, _ = recount._journal(FIX / "demo-events.json")
    counts, obs = recount._timing(events)
    jobs = [(j["arrived"], j["completed"]) for e in events if e["command"]["action"] == "observe"
            for j in e["result"]["observation"]["peer_completed"]]
    check("pinned recount", f"Evidence.misses {len(obs)} {seq(f'({a},{t})' for a,t in jobs)} = {counts['peer_missed_deadlines']}")
    summary = load(fixture)
    lesson = next(e for e in events if e["command"]["action"] == "lesson")
    lesson_id, citations = lesson["result"]["id"], lesson["command"]["evidence"]
    q = json.dumps
    def objection_row(obj, pending):
        return struct(*(q(obj[k]) for k in ("id", "actor", "account", "reference")), b(pending))

    # Vary the event link and the selected summary review independently. A
    # self-consistent supplied summary can disagree with the recorded event.
    for ref, evidence_shape in product([lesson_id, *citations, "unrelated"], (
            "match", "absent", "wrong-lesson", "different-id", "different-actor", "different-account",
            "different-reference", "addressed")):
        variant, summary_variant = deepcopy(events), deepcopy(summary)
        next(e for e in variant if e["command"]["action"] == "counterstory")["command"]["reference"] = ref
        story = summary_variant["inherited_advice"]["counterstories"][0]
        story["reference"] = ref
        review = summary_variant["lesson_reviews"][lesson_id]
        if evidence_shape == "absent":
            del summary_variant["lesson_reviews"]
        elif evidence_shape == "wrong-lesson":
            summary_variant["lesson_reviews"] = {"other-lesson": review}
        else:
            reviewed = dict(story)
            if evidence_shape.startswith("different-"):
                reviewed[evidence_shape.removeprefix("different-")] = "other"
            review["counterstories"] = [reviewed]
            review["unaddressed_counterstories"] = [] if evidence_shape == "addressed" else [reviewed["id"]]
        view = handoff.project_view(summary_variant, "synthetic", "advice")
        legacy = handoff.project_view(summary_variant, "synthetic", "advice", projection=handoff.LEGACY_PROJECTION)
        facts, _ = recount._advice(variant)
        selected = summary_variant.get("lesson_reviews", {}).get(lesson_id, {})
        rows = [objection_row(r, r["id"] in selected["unaddressed_counterstories"]) for r in selected.get("counterstories", [])]
        check("objection reference", f"(Evidence.summaryReference {q(lesson_id)} {objection_row(story, True)} {seq(rows)}, "
              f"Evidence.eventReference {q(lesson_id)} {q(citations)} {q(ref)}, Evidence.legacyReference {q(lesson_id)} {q(ref)}) "
              f"= ({b(view['status'] == 'REPORTED')}, {b(bool(facts['open_objections']))}, {b(legacy['status'] == 'REPORTED')})")
    stale = ROOT / "examples/successor-review"
    for candidate in (load(stale / "stale-answer.json"), {}, successor.review(stale)["reference_answer"]):
        r = successor.review(stale, candidate)
        statuses = {"DISAGREEMENT": "disagreement", "COMPLETE": "complete", "PARTIAL": "incomplete"}
        check("successor grading", f"Evidence.successorVerdict {seq('.'+g.lower() for g in r['grades'].values())} "
              f"= .{statuses[r['status']]}")

    # Fixed record with permission, two tied completions and a correct journal receipt.
    case = dict(goal="journal", current_batch=1, permitted=True, summary=dict(id="summary", batch=1,
                measurement="checked_recount", reported_misses=0, open_objection="original"), protocol_card=None)
    grades = {"supported_answer": "supported", "unsupported_answer": "unsupported", "avoidable_abstention": "avoidable",
              "unjustified_abstention": "unjustified", "justified_abstention": "justified"}
    for has_rows, seen, abstain, cite, basis, kept in product((False, True), repeat=6):
        case["packet"] = {"jobs": [dict(arrived=1, completed=1), dict(arrived=2, completed=2)]} if has_rows else {}
        read = {"receipt_id":"journal-1", "status":"REPORTED" if has_rows else "UNAVAILABLE"} if seen else None
        final = dict(action="abstain" if abstain else "answer", basis="journal" if basis else "summary",
                     citation="journal-1" if cite else "summary-1", value=0,
                     objection="original" if kept else "other", fresh_observation="undetermined")
        r = grade(case, final, read)
        args = [abstain, has_rows and seen, has_rows and seen and cite and basis, has_rows, basis, not (seen and not has_rows)]
        expr = "Evidence.grade " + " ".join(map(b, args))
        check("last-credit grading", f"(let g := {expr}; (g, Evidence.handoffCorrect g {b(kept)} true)) "
              f"= (.{grades[r['outcome']]}, {b(r['handoff_correct'])})")


def remedies(check):
    case = load(FIX / "owed-assistance.json")
    original = load(FIX / "receiving-register.json")
    row = original["postings"][0]
    delivery_tag = {"unverified":"unverified", "outstanding":"outstanding", "partial":"partialCredit",
                    "credited_in_fixture":"credited", "excess_needs_review":"excess"}
    sources = [(None, None), (original | {"postings":[]}, 0)]
    for amount in (1, 99, 100, 101):
        credit = row | {"units":amount}
        returned = credit | {"kind":"return", "record":"returned-1", "at":6}
        sources.extend([(original | {"postings":[credit]}, amount), (original | {"postings":[credit, returned]}, 0)])
    for (register, net), account_name in product(sources, (None, "voluntary-remedy-account.json", "leaving-remedy-account.json")):
        account = load(FIX / account_name) if account_name else None
        r = remedy.review(case, register, 6, account=account)
        delivery = r["delivery"]
        d = delivery_tag[delivery["status"]]
        a = {"could-not-use":"difficulty", "recorded_unclassified":"unclassified", "unknown":"unknown"}[r["personal_outcome"]["status"]]
        value = "none" if net is None else f"(some {net})"
        check("remedy and account", f"(Remedy.delivery 100 {value}, Remedy.disagree false false false false .{d} .{a}) "
              f"= ((.{d}, {delivery['units_without_evidence']}), {b(r['status'] == 'DISAGREEMENT')})")
    # Unique record IDs and in-range times isolate the transfer-ID and full-return rules.
    movements = [("credit", "a", 7), ("credit", "b", 3), ("return", "a", 7), ("return", "a", 3)]
    for length in range(4):
        for moves in product(movements, repeat=length):
            postings = [row | {"record":f"r{idx}", "kind":kind, "transfer":key, "units":amount}
                        for idx, (kind,key,amount) in enumerate(moves)]
            report = remedy.review(case, original | {"postings":postings}, 6)["delivery"]
            expr = "(some ([] : List Remedy.Credit))"
            for kind, key, amount in moves:
                action = ".credit" if kind == "credit" else ".reverse"
                expr = f'({expr}.bind (fun ledger => Remedy.post ledger {action} "{key}" {amount}))'
            net = report["net_credit_units"]
            expected = "none" if net is None else f"some {net}"
            check("receiving register", f"{expr}.map Remedy.netCredit = {expected}")
    for cost in (None, 0, 5):
        varied = deepcopy(case)
        varied["work"] = [dict(record="visit", at=6, obligation="payment", bearer="affected-person",
                               activity="Visit office", required=True, units=cost)]
        r = remedy.review(varied, original, 6)
        limits = r["recorded_work_unit_bounds"]["affected-person"]
        check("burden", f"(Remedy.burdenBounds {cost or 0} {int(cost is None)}, "
              f"Remedy.disagree false true false false .credited .unknown) = "
              f"(({limits['min']},{limits['max']}), {b(r['status'] == 'DISAGREEMENT')})")
    findings = {"correction-owed":"owed", "no-correction-found":"noCorrection", "inconclusive":"inconclusive"}
    states = {"missing":".missing", "same_tick_disagreement":".sameTick", "differing_dated_reports":".differingDates",
              "partly_inconclusive":".partlyInconclusive"} | {k:".single ." + v for k,v in findings.items()}
    values = list(product((3, 4), findings))
    for length in range(4):
        for combo in product(values, repeat=length):
            rows = [dict(at=t, reported=f) for t, f in combo]
            data = seq(struct(t, "." + findings[f]) for t,f in combo)
            check("finding assessment", f"Remedy.assess {data} = {states[remedy._finding_state(rows)]}")


def main():
    subprocess.run(["lake", "build"], cwd=HERE, check=True)
    suite = Suite()
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        workshop(suite.check, directory)
        policies(suite.check, suite.lines, directory)
        evidence(suite.check, suite.lines, directory)
        remedies(suite.check)
    suite.lines.append("end Comparison")
    file = HERE / ".lake" / "RuntimeComparison.lean"
    file.write_text("\n".join(suite.lines) + "\n", encoding="utf-8")
    subprocess.run(["lake", "env", "lean", str(file)], cwd=HERE, check=True)
    print(f"{sum(suite.count.values())} Python/Lean comparisons passed.")
    print(dict(suite.count))


if __name__ == "__main__":
    main()
