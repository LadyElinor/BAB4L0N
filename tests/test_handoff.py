from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from babalon.contracts import Invalid, MAX_JSON_BYTES
from babalon.handoff import EvidenceReader, handoff


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "handoff-summary.json"


class HandoffTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "summary.json"
        self.data = json.loads(EXAMPLE.read_text())
        self.data["other_workshop"] = "withheld workshop contents"
        self.data["inherited_advice"]["notes"] = "withheld internal note"
        self.path.write_text(json.dumps(self.data))

    def test_attributed_handoff(self):
        report = handoff(self.path, ["advice", "timing"], 2)
        self.assertEqual(report["status"], "COMPLETE")
        self.assertEqual(report["source"]["kind"], "operator_supplied_summary")
        self.assertFalse(report["event_replay_performed"])
        self.assertEqual(report["inspections_used"], 2)
        self.assertEqual(report["results"]["timing"]["facts"], self.data["measures"])
        advice = report["results"]["advice"]["facts"]
        self.assertEqual(advice["review_status"], "DISPUTED")
        self.assertTrue(advice["requires_new_observation"])
        self.assertTrue(advice["requires_review"])
        self.assertEqual(advice["open_objections"][0]["id"], "reply-a")
        self.assertNotIn("withheld", json.dumps(report))
        for result in report["results"].values():
            self.assertEqual(result["source_sha256"], report["source"]["sha256"])

    def add_review(self):
        advice = self.data["inherited_advice"]
        indirect = {"id": "reply-b", "actor": "neighbor", "account": "The inspection cost us time.",
                    "reference": "observe-5"}
        advice["counterstories"].append(indirect)
        advice["unaddressed_counterstories"].insert(0, indirect["id"])
        self.data["lesson_reviews"] = {"lesson-a": deepcopy(advice)}

    def test_scoped_indirect_and_direct_objections_survive(self):
        self.add_review()
        self.path.write_text(json.dumps(self.data))
        report = handoff(self.path, ["timing", "advice"], 2)
        self.assertEqual(report["status"], "COMPLETE")
        self.assertEqual(report["event_status"], "UNCHECKED")
        advice = report["results"]["advice"]
        self.assertEqual(advice["review_pointer"], "/lesson_reviews/lesson-a")
        indirect, direct = advice["facts"]["open_objections"]
        self.assertEqual(indirect, self.data["inherited_advice"]["counterstories"][1])
        self.assertEqual(direct["id"], "reply-a")
        self.assertNotIn("reference", direct)
        self.assertNotIn("withheld", json.dumps(report))
        restricted = handoff(self.path, ["timing"], 1)
        self.assertNotIn("reply-b", json.dumps(restricted))
        self.assertNotIn("lesson_reviews", json.dumps(restricted))

    def test_indirect_link_requires_consistent_selected_review(self):
        self.add_review()
        for mode in ("missing", "other-lesson", "id", "reference", "actor", "account",
                     "open-state", "duplicate-id", "duplicate-open", "unresolved-open", "oversize"):
            with self.subTest(mode=mode):
                data = deepcopy(self.data)
                reviews = data["lesson_reviews"]
                review = reviews["lesson-a"]
                if mode == "missing":
                    del data["lesson_reviews"]
                elif mode == "other-lesson":
                    reviews["lesson-b"] = reviews.pop("lesson-a")
                elif mode == "open-state":
                    review["unaddressed_counterstories"].remove("reply-b")
                elif mode == "duplicate-id":
                    review["counterstories"].append(review["counterstories"][1])
                elif mode == "duplicate-open":
                    review["unaddressed_counterstories"].append("reply-b")
                elif mode == "unresolved-open":
                    review["unaddressed_counterstories"].append("absent")
                elif mode == "oversize":
                    review["counterstories"] *= 33
                else:
                    review["counterstories"][1][mode] = "wrong"
                    if mode == "id":
                        review["unaddressed_counterstories"][0] = "wrong"
                self.path.write_text(json.dumps(data))
                result = EvidenceReader(self.path, ["advice"], 1).inspect("advice")
                self.assertEqual(result["status"], "UNAVAILABLE")
                self.assertNotIn("facts", result)

    def test_reviewed_and_addressed_indirect_objection_stays_closed(self):
        self.add_review()
        for part in (self.data["inherited_advice"], self.data["lesson_reviews"]["lesson-a"]):
            part["unaddressed_counterstories"].remove("reply-b")
        self.path.write_text(json.dumps(self.data))
        result = EvidenceReader(self.path, ["advice"], 1).inspect("advice")
        self.assertEqual(result["status"], "REPORTED")
        self.assertEqual([o["id"] for o in result["facts"]["open_objections"]], ["reply-a"])

    def test_restricted_brief_and_denial(self):
        reader = EvidenceReader(self.path, ["timing"], 1)
        self.assertEqual(reader.observe(), {"views": ["timing"], "remaining_inspections": 1})
        self.assertEqual(reader.inspect("advice"), {"status": "REFUSED", "reason": "outside_grant"})
        self.assertEqual(reader.inspect("other_workshop")["status"], "REFUSED")
        self.assertEqual(reader.inspect("timing")["status"], "REPORTED")
        report = handoff(self.path, ["timing"], 2)
        self.assertNotIn("reply-a", json.dumps(report))
        self.assertEqual(report["results"]["advice"]["reason"], "outside_grant")
        self.assertEqual(report["inspections_used"], 1)

    def test_budget_and_repeat_read(self):
        reader = EvidenceReader(self.path, ["timing", "advice"], 1)
        first = reader.inspect("advice")
        first["facts"]["status"] = "modified by caller"
        again = reader.inspect("advice")
        self.assertEqual(again["facts"]["status"], "ADVICE_ONLY")
        self.assertEqual(again["receipt_id"], first["receipt_id"])
        self.assertEqual(reader.inspect("timing")["reason"], "inspection_budget_exhausted")
        self.assertEqual(reader.observe()["remaining_inspections"], 0)
        self.assertEqual(handoff(self.path, [], 0)["inspections_used"], 0)

    def test_missing_evidence_stays_unknown_and_costs_one(self):
        self.data["inherited_advice"]["unaddressed_counterstories"] = ["absent"]
        self.data["measures"]["peer_completions"] = True
        self.path.write_text(json.dumps(self.data))
        report = handoff(self.path, ["timing", "advice"], 2)
        self.assertEqual(report["status"], "PARTIAL")
        self.assertEqual(report["inspections_used"], 2)
        for result in report["results"].values():
            self.assertEqual(result["status"], "UNAVAILABLE")
            self.assertNotIn("facts", result)

    def test_source_snapshot_is_stable(self):
        reader = EvidenceReader(self.path, ["timing"], 1)
        self.path.write_text("{}")
        result = reader.inspect("timing")
        self.assertEqual(result["facts"]["peer_completions"], 7)
        later = handoff(self.path, ["timing"], 1)
        self.assertNotEqual(result["source_sha256"], later["source"]["sha256"])
        self.assertEqual(later["results"]["timing"]["status"], "UNAVAILABLE")

    def test_source_and_grant_limits(self):
        for allowed, budget in [(["unknown"], 1), (["advice", "advice"], 2), (["timing"], True)]:
            with self.subTest(allowed=allowed, budget=budget), self.assertRaises(Invalid):
                EvidenceReader(self.path, allowed, budget)
        self.path.write_bytes(b" " * (MAX_JSON_BYTES + 1))
        with self.assertRaises(Invalid):
            EvidenceReader(self.path, [], 0)

    def test_cli_exit_status(self):
        for views, budget, code, status in [(["advice", "timing"], "2", 0, "COMPLETE"),
                                            (["timing", "advice"], "1", 3, "PARTIAL"),
                                            ([], "0", 3, "PARTIAL")]:
            with self.subTest(views=views, budget=budget):
                command = [sys.executable, "-m", "babalon", "handoff", str(self.path),
                           "--allow", *views, "--max-inspections", budget]
                result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(json.loads(result.stdout)["status"], status)
