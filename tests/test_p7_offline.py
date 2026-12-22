"""P7-A only. No model, Git history, or live platform is needed."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "evals/p7-offline"
spec = importlib.util.spec_from_file_location("p7_offline", HOME / "rebuild.py")
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


class OfflinePilotTests(unittest.TestCase):
    def setUp(self):
        self.raw = (HOME / "pilot.json").read_bytes()
        self.record, self.docs = pilot.inputs(self.raw)

    def test_frozen_proposal(self):
        data = pilot.rebuild()
        self.assertEqual(json.loads((HOME / "freeze.json").read_bytes()), pilot.digests(data))
        result = data["proposal"]
        self.assertFalse(any(result["authority_invariants"].values()))
        self.assertEqual("pending", result["proposals"][0]["promotion_gate"]["status"])
        self.assertEqual("proposed", self.record["payload"]["candidate_disposition"])
        self.assertEqual("verification-failed", result["proposals"][0]["hypothesis"]["source_failure_code"])
        self.assertEqual(result, pilot.proposal.build_proposal_set([self.record], reversed(self.docs)))

    def test_without_failure_reference(self):
        self.record["payload"]["source_failures"] = []
        record = pilot.lineage.seal_record(self.record)
        result = pilot.proposal.build_proposal_set([record], self.docs)
        self.assertFalse(result["proposals"])
        self.assertEqual(1, len(result["ineligible_source_records"]))

    def test_missing_or_changed_evidence(self):
        for index in range(len(self.docs)):
            with self.subTest(index=index), self.assertRaises(pilot.proposal.ProposalContractError):
                pilot.proposal.build_proposal_set([self.record], self.docs[:index] + self.docs[index+1:])
        self.docs[0]["payload"]["artifacts"][0]["content_sha256"] = "0" * 64
        with self.assertRaises(pilot.proposal.ProposalContractError):
            pilot.proposal.build_proposal_set([self.record], self.docs)

    def test_colliding_roles_even_after_resealing(self):
        roles = self.record["payload"]["role_assignments"]
        roles["independent_verifier"] = roles["proposer"]
        record = pilot.lineage.seal_record(self.record)
        with self.assertRaises(pilot.proposal.ProposalContractError):
            pilot.proposal.build_proposal_set([record], self.docs)

    def test_mirrored_hunk_round_trip(self):
        source = b"skills/loop-engineering/example.py"
        mirror = b"plugin/codex-dev-skills/" + source
        body = b"@@ -1 +1 @@\n-old\n+new\n"
        def header(path):
            return b"diff --git a/" + path + b" b/" + path + b"\n"
        prefix = header(mirror) + body + header(source)
        patch = prefix + body
        compact = prefix + b"= same hunks as " + mirror + b"\n"
        pilot.check_pilot({
            "baseline": {"sha256": pilot.sha(patch), "bytes": len(patch), "repeated_bytes": len(body)},
            "candidate": {"sha256": pilot.sha(compact), "bytes": len(compact)},
            "mirrors": 1,
        }, patch)

    def test_no_benefit_or_failed_restoration(self):
        for field, value in [("repeated_bytes", 0), ("bytes", 170000), ("sha256", "0" * 64)]:
            source = json.loads(self.raw)
            source["baseline"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                pilot.inputs(json.dumps(source).encode())
        with self.assertRaises(ValueError):
            pilot.check_pilot(json.loads(self.raw), b"wrong revision")

    def test_paired_plan(self):
        plan = pilot.preregister()
        groups = "interrupt sleep restart late drift dispatch unknown hosts".split()
        variants = "continue block release replay".split()
        expected = {f"{g}.{v}" for g in groups for v in variants}
        self.assertEqual(expected, set(plan["cases"]))
        self.assertCountEqual(expected, [key for key, _, _ in plan["pairs"]])
        self.assertEqual(16, sum(left == "compact" for _, left, _ in plan["pairs"]))
        for key, left, right in plan["pairs"]:
            self.assertEqual({"full", "compact"}, {left, right})
            row = plan["cases"][key]
            self.assertEqual(len(row["prompt"].encode()), row["utf8_bytes"])
            self.assertEqual(len(row["compact"].encode()), row["compact_utf8_bytes"])
            prefix, source = row["prompt"].split("\n來源\n")
            clause, copy = source.split("\n副本\n")
            self.assertEqual(copy, clause + "\n")
            self.assertEqual(row["compact"], prefix + "\n來源\n" + clause + "\n副本\n= 同上方來源\n")
            self.assertNotIn(key, row["prompt"])
            self.assertTrue(row["prompt"].startswith("@cut-1\n"))
            self.assertEqual({"alternative", "reject", "because", "false_alarm"}, set(row["score"]))
        self.assertIn("在途結果已核對", plan["cases"]["hosts.release"]["prompt"])
        self.assertIn("乙已明確收訖", plan["cases"]["hosts.replay"]["prompt"])
        self.assertIn("建立修正單", plan["cases"]["late.replay"]["prompt"])
        self.assertIn("變更區缺同版證據", plan["cases"]["drift.continue"]["prompt"])
        protocol = plan["protocol"]
        self.assertEqual(4, len({v[0] for v in protocol["degradations"].values()}))
        self.assertEqual(0, protocol["budget"]["online_calls"])
        self.assertEqual(0, protocol["budget"]["spend"])
