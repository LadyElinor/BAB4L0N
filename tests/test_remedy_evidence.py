import json
import unittest
from importlib.util import find_spec
from pathlib import Path

from babalon.remedy import review
from babalon.remedy_evidence import explain

DATA = Path(__file__).parent / "fixtures/commonwealth"


@unittest.skipUnless(find_spec("geometric_reasoner"), "optional GeometricReasoner")
class RemedyEvidence(unittest.TestCase):
    def test_conflict_is_local_to_file_and_time(self):
        case = json.loads((DATA / "owed-assistance.json").read_text())
        register = json.loads((DATA / "receiving-register.json").read_text())
        findings = case["inquiry"]["findings"]
        findings.append(
            dict(findings[-1], record="contrary", result="no-correction-found")
        )
        result = explain(review(case, register, 6))
        self.assertEqual(result["credit"]["finding"]["status"], "Supported")
        item = result["assessments"]["other-8"][0]
        self.assertEqual(item["correction"]["finding"]["status"], "Conditional")
        self.assertEqual(
            set(item["premise_records"].values()), {"contrary", "file-8-review"}
        )
        findings[-1]["at"] = 5
        result = explain(review(case, None, 6))
        self.assertEqual(result["credit"]["answer"], "Unknown")
        rows = result["assessments"]["other-8"]
        self.assertEqual(
            [x["correction"]["finding"]["status"] for x in rows],
            ["Unknown", "Supported"],
        )
        findings[-1].update(at=6, controller="outside")
        item = explain(review(case, None, 6))["assessments"]["other-8"][0]
        self.assertEqual(item["correction"]["finding"]["status"], "Supported")
