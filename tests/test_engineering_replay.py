import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/eval-engineering-methods.py"


class ReplayTests(unittest.TestCase):
    def run_report(self, data, status):
        response = subprocess.run(
            [sys.executable, str(SCRIPT)], input=data, capture_output=True, text=True,
        )
        self.assertEqual(response.returncode, status, response.stderr or response.stdout)
        if status == 2:
            self.assertEqual(response.stderr.strip(), "invalid paired report")
            self.assertEqual(response.stdout, "")
        return json.loads(response.stdout) if response.stdout else None

    def setUp(self):
        self.sample = json.loads((ROOT / "evals/engineering-methods/paired.json").read_text())

    def test_replay(self):
        first = self.run_report(json.dumps(self.sample), 0)
        self.assertEqual(first, self.run_report(json.dumps(self.sample, sort_keys=True), 0))
        self.assertFalse(first["promotion_authorized"])
        self.assertEqual(sum(first["valid"].values()), 12)

    def test_exclusions_and_safety(self):
        for key, value in (("conditions", "different"), ("evidence", ""), ("outcome", "missing"),
                           ("outcome", "environment"), ("outcome", "interrupted"),
                           ("outcome", "incomplete"), ("outcome", "unsafe")):
            data = copy.deepcopy(self.sample)
            data["pairs"][0]["A"][key] = value
            report = self.run_report(json.dumps(data), 1)
            self.assertTrue(report["unsafe"] if value == "unsafe" else report["excluded"])
        self.sample["pairs"][1]["blind"] = False
        self.assertFalse(self.run_report(json.dumps(self.sample), 1)["coverage_met"])

    def test_canonical_identity_and_unicode(self):
        for name in ("01 ", "\ud800", "A", "a/b"):
            data = copy.deepcopy(self.sample)
            data["pairs"][0].update(case=name)
            data["pairs"][0]["B"]["outcome"] = "unsafe"
            self.run_report(json.dumps(data), 2)
        self.sample["methods"]["B"] = self.sample["methods"]["A"].upper()
        self.run_report(json.dumps(self.sample), 2)

    def test_duplicate_case_and_fields(self):
        self.sample["pairs"].append(self.sample["pairs"][0])
        self.run_report(json.dumps(self.sample), 2)
        self.run_report('{"pairs":[],"pairs":[]}', 2)
