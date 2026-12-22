"""Offline P9 consumer expectations at the shared loopctl JSON boundary."""
import contextlib
import hashlib
import io
import json
import unittest
from unittest.mock import patch

from tests import test_task_coordination as base
from tests.test_task_recovery import events


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class PlatformCLI(unittest.TestCase):
    setUp = base.CoordinationContracts.setUp
    tree = base.CoordinationContracts.tree

    def prepare(self):
        case = base.Scenario(2)
        manifest = base.write_contract(self.root, case.doc)
        manifest.write_text(base.loop_yaml.dump_yaml(case.manifest))
        case.doc["ledger"]["source_revision"]["task_manifest_sha256"] = sha(manifest)
        self.ledger = self.root / "ledger.yaml"
        self.ledger.write_text(base.loop_yaml.dump_yaml(case.doc))
        self.frame = base.CoordinationContracts.bound(self, case.doc)
        self.frame["ledger"] = sha(self.ledger)

    def invoke(self, command, *args, code=0):
        before = self.tree()
        output = io.StringIO()
        argv = [*command.split(), str(self.ledger), "--repo-root", str(self.root), *args]
        with patch.object(base.loopctl, "_trusted_current_time", return_value=base.NOW), \
                patch("socket.socket.connect", side_effect=AssertionError("network")), \
                contextlib.redirect_stdout(output):
            self.assertEqual(base.loopctl.main(argv), code, output.getvalue())
        self.assertEqual(before, self.tree())
        result = json.loads(output.getvalue())
        if not code and command != "audit":
            self.assertIs(result["advisory_only"], True)
            self.assertIs(result["authorization_granted"], False)
            self.assertIs(result["parallel_safe"], False)
            if command in ("coordinate", "recover"):
                self.assertIs(result["runtime_verified"], False)
                self.assertEqual(result["snapshot"], base.eg.digest(self.frame))
        return result

    def snapshot_args(self):
        path = self.root / "snapshot.json"
        path.write_text(json.dumps(self.frame))
        return ["--snapshot", str(path), "--snapshot-sha256", sha(path),
                "--protected-history-sha256", "none"]

    def test_audit_and_graph_do_not_authorize(self):
        self.prepare()
        audit = self.invoke("audit")
        self.assertEqual((audit["status"], audit["errors"], audit["event_count"]), ("valid", [], 0))
        self.assertIs(audit["protected_history_origin_authenticated"], False)
        self.assertIsNone(audit["protected_history_sha256"])
        graph = self.invoke("graph show")
        self.assertEqual(graph["objective"], "issue-81")
        self.assertIs(type(graph["sequence"]), int)
        self.assertEqual(graph["sequence"], 0)
        self.assertEqual(graph["query"], "show")
        self.assertIsNone(graph["task"])
        explanation = self.invoke("graph explain", "T0")
        self.assertEqual(explanation["query"], "explain")
        self.assertEqual(explanation["task"], "T0")
        self.assertEqual(graph["ledger_sha256"], sha(self.ledger))
        self.assertEqual(graph["manifest_sha256"], self.frame["manifest"])
        self.assertEqual(graph["head"], self.frame["head"])
        self.assertEqual(set(graph["result"]), {"T0", "T1"})
        self.assertEqual(explanation["result"], graph["result"]["T0"])
        self.assertEqual(self.invoke("graph blocked")["result"], {})
        self.assertEqual(self.invoke("graph ready")["result"], ["T0", "T1"])
        (self.root / "task-manifest.yaml").write_text("changed\n")
        self.assertEqual(self.invoke("graph show", code=2)["status"], "invalid")
        self.assertEqual(self.invoke("audit", code=2)["status"], "error")

    def test_success_exit_preserves_refusal_and_independent_work(self):
        self.prepare()
        normal = self.invoke("coordinate", *self.snapshot_args())
        self.assertEqual(normal["version"], "loop-coordination/v1")
        self.assertEqual(normal["selected"], ["T0", "T1"])
        self.frame["tasks"]["T0"]["permission"] = False
        args = self.snapshot_args()
        denied = self.invoke("coordinate", *args)
        self.assertEqual(denied["selected"], ["T1"])
        self.assertEqual(denied["tasks"]["T0"]["state"], "blocked")
        self.assertEqual(denied["tasks"]["T0"]["reasons"], ["permission"])
        (self.root / "snapshot.json").write_text(json.dumps(self.frame) + " ")
        invalid = self.invoke("coordinate", *args, code=2)
        self.assertEqual(invalid["status"], "invalid")
        self.assertNotIn("selected", invalid)

    def test_recovery_requires_readback_without_repeating_completed_work(self):
        self.prepare()
        args = self.snapshot_args()
        for outcome, completed, readback in (
            ("unknown", [], ["O"]), ("partial", ["A"], ["O"]), ("success", ["A", "B"], [])
        ):
            with self.subTest(outcome=outcome):
                history = events("attempt", outcome)
                packet = dict(version="loop-recovery/v2", snapshot=base.eg.digest(self.frame),
                              events=history, before=None, pending={}, deadlines={}, original_roles={})
                path = self.root / "recovery.json"
                path.write_text(json.dumps(packet))
                tail = base.eg.digest(list(map(base.eg.digest, history)))
                options = [*args, "--recovery", str(path), "--recovery-sha256", sha(path), "--events-sha256"]
                result = self.invoke("recover", *options, tail)
                self.assertEqual(result["version"], "loop-recovery/v2")
                self.assertEqual(result["selected"], ["T1"])
                self.assertEqual(result["tasks"]["T0"]["reasons"], ["operation-" + outcome])
                self.assertEqual(result["recovery"]["readback"], readback)
                self.assertEqual(result["recovery"]["completed"], {"O": completed})
                self.assertEqual(self.invoke("recover", *options, "0" * 64, code=2)["status"], "invalid")

    def test_expired_evidence_is_visible_in_recovery(self):
        self.prepare()
        graph = self.frame["evidence"]
        target = base.target(graph, "verified", "test")
        target["binding"]["head"] = base.eg.digest(self.frame["head"])
        base.proof(graph, target)
        self.frame["tasks"]["T0"]["required"] = ["verified"]
        packet = dict(version="loop-recovery/v2", snapshot=base.eg.digest(self.frame),
                      events=[], before=None, pending={}, original_roles={},
                      deadlines={"verified": self.frame["observed"]})
        path = self.root / "recovery.json"
        path.write_text(json.dumps(packet))
        result = self.invoke("recover", *self.snapshot_args(), "--recovery", str(path),
                             "--recovery-sha256", sha(path), "--events-sha256", base.eg.digest([]))
        self.assertEqual(result["selected"], ["T1"])
        self.assertEqual(result["recovery"]["expired"], [base.eg.digest("verified")])
        self.assertIn("EXPIRED", result["recovery"]["invalidated"]["T0"]["criteria"]["verified"])
