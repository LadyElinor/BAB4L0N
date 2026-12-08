"""Read-only, per-run evidence inspection for a Commonwealth successor handoff."""
from copy import deepcopy
import hashlib
from pathlib import Path

from .contracts import MAX_JSON_BYTES, Invalid, digest, integer, label, parse_json, prose


SOURCE_REVISION = "ae5037b0dcf1e51a6f30614996ffcd0bbb01f584"
SOURCE_SHA256 = "2481fcd7c0ae84784c97d9e02d49c2992549c79747347a86d833ec27090ba8c1"
SOURCE_PATH = "examples/demo-summary.json"
VIEWS = ("timing", "advice")
LEGACY_PROJECTION = "babalon.commonwealth-handoff.v1"
PROJECTION = "babalon.commonwealth-handoff.v2"


def _timing(summary):
    measures = summary["measures"]
    counts = {}
    for name in ("peer_completions", "peer_on_time_arrivals", "peer_missed_deadlines"):
        value = measures[name]
        integer(value, 0, 2**63 - 1)
        counts[name] = value
    return counts


def _stories_by_id(rows):
    if type(rows) is not list or len(rows) > 64:
        raise Invalid("expected a bounded list of counterstories")
    stories = {}
    for row in rows:
        story = {key: row[key] for key in ("id", "actor", "account", "reference")}
        for key in ("id", "actor", "reference"):
            label(story[key])
        prose(story["account"])
        if story["id"] in stories:
            raise Invalid("duplicate counterstory id")
        stories[story["id"]] = story
    return stories


def _open_ids(ids, stories):
    if type(ids) is not list or len(ids) > 64:
        raise Invalid("expected a bounded list of open references")
    for story_id in ids:
        label(story_id)
        if story_id not in stories:
            raise Invalid("unresolved counterstory reference")
    if len(set(ids)) != len(ids):
        raise Invalid("duplicate open counterstory reference")
    return ids


def _advice(summary, projection):
    advice = summary["inherited_advice"]
    answer = {}
    for key in ("lesson", "status", "review_status"):
        label(advice[key])
        answer[key] = advice[key]
    for key in ("requires_new_observation", "requires_review"):
        if type(advice[key]) is not bool:
            raise Invalid("expected boolean in inherited advice")
        answer[key] = advice[key]
    lesson = advice["lesson"]
    stories = _stories_by_id(advice["counterstories"])
    open_ids = _open_ids(advice["unaddressed_counterstories"], stories)
    indirect = [key for key, story in stories.items() if story["reference"] != lesson]
    review_pointer = None
    if indirect:
        if projection == LEGACY_PROJECTION:
            raise Invalid("v1 requires a direct lesson reference")
        # The upstream summary groups linked objections under the lesson it reviewed.
        # This confirms the summary's attribution, not independent event provenance.
        review = summary["lesson_reviews"][lesson]
        reviewed = _stories_by_id(review["counterstories"])
        pending = _open_ids(review["unaddressed_counterstories"], reviewed)
        for key in indirect:
            if reviewed.get(key) != stories[key] or (key in pending) != (key in open_ids):
                raise Invalid("indirect objection differs from the selected lesson review")
        review_pointer = "/lesson_reviews/" + lesson
    objections = []
    for key in open_ids:
        story = stories[key]
        objection = {field: story[field] for field in ("id", "actor", "account")}
        if story["reference"] != lesson:
            objection["reference"] = story["reference"]
        objections.append(objection)
    answer["open_objections"] = objections
    return answer, review_pointer


def validate_grant(allowed, max_inspections):
    if type(allowed) not in (list, tuple) or any(v not in VIEWS for v in allowed):
        raise Invalid("unknown evidence view")
    if len(set(allowed)) != len(allowed):
        raise Invalid("duplicate evidence view")
    integer(max_inspections, 0, len(VIEWS))
    return tuple(v for v in VIEWS if v in allowed)


def load_snapshot(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_JSON_BYTES + 1)
    if len(raw) > MAX_JSON_BYTES:
        raise Invalid("summary exceeds one MiB")
    summary = parse_json(raw.decode("utf-8"))
    if type(summary) is not dict:
        raise Invalid("expected a workshop summary object")
    return raw, summary


def project_view(summary, source_hash, view, *, projection=PROJECTION):
    if projection not in (PROJECTION, LEGACY_PROJECTION):
        raise Invalid("unsupported handoff projection")
    pointer = {"timing": "/measures", "advice": "/inherited_advice"}[view]
    result = {"view": view, "source_sha256": source_hash, "pointer": pointer}
    try:
        if view == "timing":
            result["facts"] = _timing(summary)
        else:
            facts, review_pointer = _advice(summary, projection)
            result["facts"] = facts
            if review_pointer is not None:
                result["review_pointer"] = review_pointer
    except (Invalid, KeyError, TypeError):
        result["status"] = "UNAVAILABLE"
        result["reason"] = "missing_or_invalid_evidence"
    else:
        result["status"] = "REPORTED"
    result["receipt_id"] = digest(result)
    return result


class EvidenceReader:
    """Trusted one-shot reader. Only the brief and inspect responses go to a policy."""
    def __init__(self, path, allowed, max_inspections):
        self._allowed = validate_grant(allowed, max_inspections)
        raw, self._summary = load_snapshot(path)
        self._source = hashlib.sha256(raw).hexdigest()
        self._remaining = max_inspections
        self._reads = {}

    def observe(self):
        return {"views": list(self._allowed), "remaining_inspections": self._remaining}

    def inspect(self, view):
        if view not in self._allowed:
            return {"status": "REFUSED", "reason": "outside_grant"}
        if view in self._reads:
            return deepcopy(self._reads[view])
        if not self._remaining:
            return {"status": "REFUSED", "reason": "inspection_budget_exhausted"}
        # An inspection costs one even when the source cannot answer the question.
        self._remaining -= 1
        result = project_view(self._summary, self._source, view)
        self._reads[view] = result
        return deepcopy(result)

    def provenance(self):
        source = {"sha256": self._source, "kind": "operator_supplied_summary"}
        if self._source == SOURCE_SHA256:
            source.update(kind="pinned_exposed_fixture", repository="LadyElinor/unfinished-commonwealth",
                          revision=SOURCE_REVISION, path=SOURCE_PATH)
        return source


def handoff(path, allowed, max_inspections):
    reader = EvidenceReader(path, allowed, max_inspections)
    brief = reader.observe()
    results = {}
    for view in VIEWS:
        if view not in brief["views"]:
            results[view] = {"status": "UNINSPECTED", "reason": "outside_grant"}
        elif not reader.observe()["remaining_inspections"]:
            results[view] = {"status": "UNINSPECTED", "reason": "inspection_budget_exhausted"}
        else:
            results[view] = reader.inspect(view)
    complete = all(item["status"] == "REPORTED" for item in results.values())
    return {"profile": PROJECTION, "status": "COMPLETE" if complete else "PARTIAL",
            "assurance": "source_summary_only", "event_replay_performed": False,
            "event_status": "UNCHECKED", "protocol_status": "UNCHECKED",
            "external_authority": "NONE", "source": reader.provenance(), "grant": brief,
            "inspections_used": max_inspections - reader.observe()["remaining_inspections"],
            "results": results}
