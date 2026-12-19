"""Check on-demand policy delivery. Actual decisions require a separate blind run."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evals/engineering-methods/cases.json"
METHODS = ("Investigation", "Bug Fix", "Feature", "Refactoring", "Performance", "Hillclimb")


class EngineeringMethodsTests(unittest.TestCase):
    def test_distinct_examples_and_required_observations(self):
        cases = json.loads(CASES.read_text(encoding="utf-8"))
        self.assertEqual(set(cases), set(METHODS))
        prompts = set()
        text = (ROOT / "policies/reusable-workflow-details.md").read_text()
        for method, rows in cases.items():
            body = text.split("#### " + method + "\n", 1)[1].split("\n#", 1)[0]
            self.assertEqual([row["kind"] for row in rows], ["normal"] * 3 + ["boundary"] * 2)
            for row in rows:
                with self.subTest(method=method, request=row["request"]):
                    self.assertNotIn(row["request"], prompts)
                    prompts.add(row["request"])
                    self.assertIn(row["observe"], body)
        self.assertEqual(len(prompts), 30)

    def test_method_entry_and_packaging(self):
        for name in ("reusable-workflow-contract.md", "reusable-workflow-details.md"):
            source = ROOT / "policies" / name
            self.assertEqual(source.read_bytes(), (ROOT / "plugin/codex-dev-skills/policies" / name).read_bytes())
            self.assertIn(f"source: policies/{name}", (ROOT / "catalog.yaml").read_text())
        core = (ROOT / "policies/reusable-workflow-contract.md").read_text()
        self.assertIn("reusable-workflow-details.md#engineering-methods", core)
        self.assertNotIn("#### Hillclimb", core)
