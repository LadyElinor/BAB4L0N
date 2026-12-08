"""Index Babalon's Python declarations and Markdown sections, then check the rule map."""
import ast
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def declarations(body, prefix=""):
    for item in body:
        if isinstance(item, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            name = prefix + item.name
            yield name, item.lineno
            if isinstance(item, ast.ClassDef):
                yield from declarations(item.body, name + ".")


def headings(source):
    fence = None
    for line, raw in enumerate(source.splitlines(), 1):
        if marker := re.match(r"^\s*(`{3,}|~{3,})", raw):
            token = marker[1]
            if fence is None:
                fence = token
            elif token.startswith(fence):
                fence = None
        elif fence is None and (match := re.fullmatch(r"#{1,6}\s+(.+)", raw)):
            yield match[1].strip(), line


def main():
    sources, sections, hashes = {}, {}, {}
    docs = [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md"), *(ROOT / "reports").glob("*.md"),
            *(ROOT / "examples").rglob("*.md")]
    for path in sorted([*(ROOT / "babalon").rglob("*.py"), *docs]):
        relative = path.relative_to(ROOT).as_posix()
        raw = path.read_bytes()
        hashes[relative] = hashlib.sha256(raw).hexdigest()
        text = raw.decode()
        python = path.suffix == ".py"
        entries = declarations(ast.parse(text).body) if python else headings(text)
        index = sources if python else sections
        for name, line in entries:
            index.setdefault(relative + "#" + name, []).append(line)
    with (HERE / "source_map.tsv").open(encoding="utf-8") as stream:
        rules = list(csv.DictReader(stream, delimiter="\t"))
    out = HERE / ".lake"
    out.mkdir(exist_ok=True)
    q = lambda value: json.dumps(value, ensure_ascii=False)
    lines = ["import Babalon", "open Babalon.Catalog", "namespace Audit", "set_option maxRecDepth 20000",
             "set_option maxHeartbeats 10000000", f"def sources : List String := {q(list(sources))}",
             f"def headings : List String := {q(list(sections))}"]
    rows = []
    for rule in rules:
        for key, index in (("source", sources), ("heading", sections)):
            locations = index.get(rule[key], [])
            if len(locations) != 1:
                raise ValueError(f"Missing or ambiguous {key} for {rule['id']}: {rule[key]}")
            rule[key + "_line"] = locations[0]
        if not re.fullmatch(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)*", rule["theorem"]):
            raise ValueError("Invalid Lean declaration name")
        lines.append(f"#check Babalon.{rule['theorem']}")
        rows.append("⟨" + ", ".join(q(rule[k]) for k in ("id", "source", "heading")) + "⟩")
    lines += ["def rules : List Rule := [" + ", ".join(rows) + "]",
              "theorem every_reference_resolves : resolved sources headings rules = true := by decide",
              "end Audit"]
    generated = out / "SourceCheck.lean"
    generated.write_text("\n".join(lines) + "\n", encoding="utf-8")
    subprocess.run(["lake", "build"], cwd=HERE, check=True)
    subprocess.run(["lake", "env", "lean", str(generated)], cwd=HERE, check=True, stdout=subprocess.DEVNULL)
    (out / "source-index.json").write_text(json.dumps(dict(hashes=hashes, declarations=sources,
                                           headings=sections, rules=rules), indent=2) + "\n", encoding="utf-8")
    print(f"{len(rules)} rule mappings checked against {len(sources)} declarations and {len(sections)} headings.")


if __name__ == "__main__":
    main()
