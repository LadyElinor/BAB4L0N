"""Optional handoff compatibility check using the upstream source pinned by Babalon."""
from pathlib import Path
import argparse
import json
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from babalon import handoff, recount
from babalon.contracts import canonical

PIN = "ae5037b0dcf1e51a6f30614996ffcd0bbb01f584"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="clean upstream checkout at the pinned revision")
    checkout = parser.parse_args().checkout.resolve()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain", "--", "commonwealth"], cwd=checkout, text=True)
    if revision != PIN or dirty:
        raise SystemExit(f"Expected upstream {PIN} with a clean commonwealth/ directory")
    sys.path.insert(0, str(checkout))
    from commonwealth.experiment import demo, dispatch
    from commonwealth.report import summarize

    with tempfile.TemporaryDirectory() as tmp:
        case = demo(Path(tmp) / "demo.sqlite")
        source = Path(tmp) / "summary.json"

        def project():
            source.write_text(canonical(summarize(case.state())), encoding="ascii")
            return handoff.handoff(source, ["advice", "timing"], 2)

        before = project()
        for target, expected_id in [("observe-5", "counterstory-24"), ("testify-6", "counterstory-25")]:
            decision = dispatch(case, "counterstory", actor="neighbor", reference=target,
                                account="The cost of this evidence remains disputed.")
            if decision["id"] != expected_id:
                raise ValueError("Unexpected upstream counterstory ID")
        after = project()
        result = after["results"]["advice"]
        facts, _ = recount._advice(case.events())
        objections = result["facts"]["open_objections"]
        if (before["status"] != "COMPLETE" or after["status"] != "COMPLETE"
                or result["review_pointer"] != "/lesson_reviews/lesson-14"
                or [o["id"] for o in objections] != ["counterstory-16","counterstory-24","counterstory-25"]
                or [o.get("reference") for o in objections] != [None, "observe-5", "testify-6"]
                or objections != facts["open_objections"]):
            raise ValueError("The summary did not preserve the attributed event objections")
        print(json.dumps(dict(original=before["status"], extended=after["status"], objections=objections), indent=2))


if __name__ == "__main__":
    main()
