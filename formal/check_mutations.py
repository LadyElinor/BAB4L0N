"""Require the original witness to pass and a type-correct rule change to falsify it."""
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
# Include each definition and its dependencies up to the first theorem about it.
CASES = [
    ("record allowance at equality", "Host", "theorem replay_preserves_state", "end Host\nend Babalon",
     "s.records < p.rows", "s.records ≤ p.rows",
     "open Babalon Babalon.Host\nexample : decideFresh ⟨1,1,2,false,false⟩ "
     "⟨.fresh,true,true,.act,true,true,true,.sum,.sum,2⟩ = .committed := by decide"),
    ("stop at first contract mismatch", "Policy", "/-- Every mapping finishes", "end Babalon.Policy",
     "else []\n    else completions", "else completions mapping rest slots records\n    else completions",
     "open Babalon Babalon.Policy\nexample : completions (fun _ => .count) "
     "[⟨1,.sum,true,1⟩, ⟨2,.count,true,1⟩] 2 2 = [] := by decide"),
    ("exhausted inspection budget", "Evidence", "theorem revoked_policy_replay_redacts", "end Babalon.Evidence",
     "s.cache.length ≥ s.cap", "s.cache.length > s.cap",
     "open Babalon.Evidence\nexample : (issue ⟨[.timing],0,false,[],[]⟩ .timing true).1.decision "
     "= .exhausted := by decide"),
    ("supporting-evidence objection falls out of handoff", "Evidence", "theorem reviewed_objection_survives", "end Babalon.Evidence",
     "story.reference == lesson || review.contains story", "story.reference == lesson",
     'open Babalon.Evidence\ndef obj : Objection := ⟨"counterstory-24","neighbor","disputed","observe-5",true⟩\n'
     'example : summaryReference "lesson-14" obj [obj] = true := by decide'),
    ("simultaneous opposing findings", "Remedy", "theorem duplicate_votes_do_not_settle_conflict", "end Babalon.Remedy",
     "b.atTick == a.atTick", "b.atTick != a.atTick",
     "open Babalon.Remedy\nexample : assess [⟨2,.owed⟩, ⟨2,.noCorrection⟩] = .sameTick := by decide"),
]


def lean(file):
    return subprocess.run(["lake", "env", "lean", str(file)], cwd=HERE, capture_output=True, text=True)


def main():
    subprocess.run(["lake", "build"], cwd=HERE, check=True)
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "Witness.lean"
        for label, module, boundary, ending, old, new, witness in CASES:
            source = (HERE / "Babalon" / (module + ".lean")).read_text()
            if source.count(boundary) != 1:
                raise ValueError(boundary)
            definitions = source.split(boundary)[0] + ending + "\n"
            if definitions.count(old) != 1:
                raise ValueError(old)
            file.write_text(definitions + witness + "\n")
            original = lean(file)
            original.check_returncode()
            mutant = definitions.replace(old, new)
            file.write_text(mutant)
            lean(file).check_returncode()
            file.write_text(mutant + witness + "\n")
            result = lean(file)
            if not result.returncode or "is false" not in result.stdout + result.stderr:
                raise RuntimeError(f"Expected a false proposition for {label}: {result.stdout}{result.stderr}")
            print("Rejected:", label)


if __name__ == "__main__":
    main()
