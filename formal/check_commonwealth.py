"""Optional handoff compatibility check using the upstream source pinned by Babalon."""
from pathlib import Path
import argparse
import hashlib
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
        def project():
            summary = summarize(case.state())
            sha = hashlib.sha256(canonical(summary).encode("ascii")).hexdigest()
            return handoff.project_view(summary, sha, "advice")
        before = project()
        decision = dispatch(case, "counterstory", actor="neighbor", reference="observe-5",
                            account="The cost of this observation remains disputed.")
        after = project()
        facts, _ = recount._advice(case.events())
        ids = [o["id"] for o in facts["open_objections"]]
        if (before["status"], after["status"], decision["id"], ids) != (
                "REPORTED", "UNAVAILABLE", "counterstory-24", ["counterstory-16", "counterstory-24"]):
            raise ValueError("The reported cross-project example no longer reproduces")
        print(json.dumps(dict(original=before["status"], extended=after["status"],
                              event_objections=ids), indent=2))


if __name__ == "__main__":
    main()
