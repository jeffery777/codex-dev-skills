"""The handoff must preserve the entire ordered objective, not just one step."""
from pathlib import Path
import hashlib
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs/plans/graph-engineering.md"


def intact(markdown):
    # Bind each step's meaning to the independently reviewed plan. A new
    # revision needs independent review before updating this expectation.
    if hashlib.sha256(markdown.encode()).hexdigest() != (
        "8baefc2852d7c88840031f8f53153d9c8fbac751c56395069d9c4cb897af30b7"
    ):
        return False
    required = (
        "首輪依 P0 → P1 → P2 → P3 交付。P4～P8 僅規劃。",
        "保留已驗收且未漂移的結果。",
        "禁止實際派工", "不啟動工作者", "逾時不得自行釋放或重派",
        "合計至少 12 組", "不計入有效組數", "摘要若遺漏、調序或要求重做，先回到原始來源。",
    )
    if not all(item in markdown for item in required):
        return False
    stages = re.findall(r"^\| (P\d+) ", markdown, re.M)
    steps = re.findall(r"^\d+\. (P\d+\.\d+) ", markdown, re.M)
    return stages == [f"P{i}" for i in range(9)] and steps == [
        f"P{i}.{j}" for i, n in enumerate((5, 6, 6, 6)) for j in range(1, n + 1)
    ]


class GraphRoadmapTests(unittest.TestCase):
    def test_complete_order(self):
        plan = PLAN.read_text(encoding="utf-8")
        self.assertTrue(intact(plan))
        bodies = re.findall(r"^\d\. P1\.[12] (.+)$", plan, re.M)
        swapped = plan.replace(bodies[0], "TEMP").replace(bodies[1], bodies[0]).replace("TEMP", bodies[1])
        for damaged in (
            swapped,
            re.sub(r"5\. P0\.5 .*", "5. P0.5 重做已驗收工作", plan),
            plan.replace("| P4 ", "| missing "),
            plan.replace("| P4 ", "| tmp ").replace("| P5 ", "| P4 ").replace("| tmp ", "| P5 "),
            plan.replace("P0 → P1 → P2", "P0 → P2 → P1"),
            plan.replace("禁止實際派工", "自動派工"),
            plan.replace("保留已驗收且未漂移的結果", "重做所有工作"),
            plan + "\n| P0 重做 |",
            plan.replace("5. P0.5 ", "5. 遺漏 "),
        ):
            self.assertFalse(intact(damaged))

    def test_governance_survives_handoff(self):
        plan = PLAN.read_text(encoding="utf-8")
        baseline = PLAN.with_name("graph-baseline.md").read_text(encoding="utf-8")
        layers = ["S1", "S2", "S3", "S4"]
        self.assertEqual(re.findall(r"^\| (S\d+) ", plan, re.M), layers)
        self.assertEqual(re.findall(r"^### (S\d+) ", baseline, re.M), layers)
        for state in ("PASS", "FAIL", "NOT_RUN", "UNAVAILABLE", "NOT_APPLICABLE"):
            self.assertIn(state, plan)
        for clause in ("普通審查與 S1 均不能代替", "禁止盲目重送", "收據失敗復原"):
            self.assertIn(clause, plan)
            self.assertFalse(intact(plan.replace(clause, "")))
        self.assertIn("第一個父提交", baseline)
        self.assertIn("不抓取缺少的資料", baseline)

    def test_entry_and_references(self):
        roadmap = (ROOT / "docs/roadmap.md").read_text(encoding="utf-8")
        for path in (PLAN, PLAN.with_name("graph-baseline.md")):
            self.assertIn(f"({path.relative_to(ROOT / 'docs')})", roadmap)
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if not link.startswith("https://"):
                    relative, _, anchor = link.partition("#")
                    target = path.parent / relative
                    self.assertTrue(target.is_file(), link)
                    if anchor:
                        text = target.read_text(encoding="utf-8")
                        headings = re.findall(r"^#+ (.+)$", text, re.M)
                        anchors = {h.lower().replace(" ", "-") for h in headings}
                        anchors.update(re.findall(r'<a id="([^"]+)"', text))
                        self.assertIn(anchor, anchors)
