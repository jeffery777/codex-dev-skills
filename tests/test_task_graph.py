import contextlib
import datetime as dt
import io
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests.test_loopctl import (completed_v2_contract, loopctl, loop_yaml,
                          materialized_claim_contract, valid_v2, write_contract)
import task_graph


def fixture(count):
    doc = valid_v2()
    tasks = []
    for i in range(count):
        tasks.append({"id": f"T{i}", "dependencies": [f"T{i-1}"] if i else [],
                      "scope": {"in": [f"file{i}"]}, "dod": ["ok"], "verification": ["check"],
                      "initial_status": "planned" if i else "ready"})
    doc["tasks"] = [{"id": t["id"], "status": t["initial_status"], "evidence": {}} for t in tasks]
    return doc, {"project": {"schema_version": 2, "objective_id": "issue-81"}, "tasks": tasks}


def query(doc, manifest, operation, key=None):
    definitions = loop_yaml.manifest_definitions(manifest)
    return task_graph.project(doc, manifest, definitions, operation, key,
                              dt.datetime.now(dt.timezone.utc))["result"]


class GraphTests(unittest.TestCase):
    def test_diamond(self):
        doc, manifest = fixture(4)
        tasks = manifest["tasks"]
        tasks[2]["dependencies"] = ["T0"]
        tasks[3]["dependencies"] = ["T1", "T2"]
        self.assertEqual(query(doc, manifest, "order"), ["T0", "T1", "T2", "T3"])
        self.assertEqual(query(doc, manifest, "dependencies", "T3"),
                         {"direct": ["T1", "T2"], "all": ["T0", "T1", "T2"]})
        self.assertEqual(query(doc, manifest, "dependents", "T0")["all"], ["T1", "T2", "T3"])
        self.assertEqual(query(doc, manifest, "ready"), ["T0"])
        doc["tasks"][0]["status"] = "done"
        for i in (1, 2, 3):
            doc["tasks"][i]["status"] = "ready"
        self.assertEqual(query(doc, manifest, "ready"), ["T1", "T2"])
        doc["tasks"][1]["status"] = "accepted"
        self.assertEqual(query(doc, manifest, "explain", "T3")["waiting_for"], ["T2"])
        doc["tasks"][2]["status"] = "done"
        self.assertEqual(query(doc, manifest, "ready"), ["T3"])

    def test_missing_scope_and_busy_overlap(self):
        doc, manifest = fixture(2)
        manifest["tasks"][1].update(dependencies=[], ownership={"expected_paths": ["file0"]})
        doc["tasks"][1]["status"] = "in_progress"
        self.assertEqual(query(doc, manifest, "conflicts"), [
            {"T0": "manifest#/tasks/0/scope/in/0", "T1": "manifest#/tasks/1/ownership/expected_paths/0"}
        ])
        self.assertFalse(query(doc, manifest, "ready"))
        manifest["tasks"][0]["scope"] = {}
        self.assertIn("missing:scope", query(doc, manifest, "blocked")["T0"])

    def test_unreleased_terminal_owner(self):
        doc, manifest = fixture(2)
        doc["tasks"][0]["status"] = "done"
        doc["tasks"][1]["status"] = "ready"
        manifest["tasks"][1]["scope"]["in"] = ["./file0"]
        doc["claims"] = [{"task_id": "T0", "status": "active", "owner": {"id": "工程師"},
                          "lease_expires_at": "2000-01-01T00:00:00Z"}]
        self.assertEqual(query(doc, manifest, "ready"), [])
        self.assertIn("busy-resource", query(doc, manifest, "blocked")["T1"])
        doc["claims"][0]["status"] = "released"
        self.assertEqual(query(doc, manifest, "ready"), ["T1"])

    def test_references_and_optional_lists(self):
        doc, manifest = fixture(1)
        del doc["claims"], doc["human_gates"]
        doc["tasks"][0]["id"] = manifest["tasks"][0]["id"] = "任務"
        doc["tasks"][0]["blocker"] = {"reason": "private details"}
        node = query(doc, manifest, "explain", "任務")
        self.assertEqual(node["references"]["blocker"], "ledger#/tasks/0/blocker")
        self.assertEqual(node["references"]["dod"], "manifest#/tasks/0/dod")
        self.assertEqual(node["references"]["evidence"], "ledger#/tasks/0/evidence")
        self.assertNotIn("private details", str(node))
        self.assertIn("recorded-blocker", node["reasons"])

    def test_reject_bad_graph(self):
        for deps in (["T2"], ["missing"], ["T1", "T1"]):
            doc, manifest = fixture(3)
            manifest["tasks"][2]["dependencies"] = deps
            with self.assertRaises(ValueError):
                query(doc, manifest, "show")
        for duplicate in (True, False):
            doc, manifest = fixture(3)
            if duplicate:
                manifest["tasks"][2]["id"] = "T1"
            else:
                manifest["tasks"][1]["dependencies"] = ["T2"]
            with self.assertRaises(ValueError):
                query(doc, manifest, "order")

    def test_deep_chain(self):
        doc, manifest = fixture(10000)
        self.assertEqual(len(query(doc, manifest, "dependencies", "T9999")["all"]), 9999)

    def test_ambiguous_yaml(self):
        for raw in (b"x: 1\nx: 2", b"x: &x [*x]", b"x: " + b"[" * 70 + b"]" * 70):
            with self.assertRaises(ValueError):
                loop_yaml.parse_graph_yaml(raw)


class GraphCliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name).resolve()
        self.path = self.root / "ledger.yaml"

    def call(self, *extra, code=0, op="ready"):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = loopctl.main(["graph", op, str(self.path), "--repo-root", str(self.root), *extra])
        self.assertEqual(status, code, out.getvalue())
        return out.getvalue()

    def test_ledger_binding_cannot_be_replaced_by_spec(self):
        doc = valid_v2()
        write_contract(self.root, doc)
        doc["ledger"]["loop_spec"] = self.path.name
        self.path.write_text(loop_yaml.dump_yaml(doc))
        read = loopctl._bound_contract_bytes

        def replace_after_read(target, root, digest, label):
            result = read(target, root, digest, label)
            if label == "ledger":
                self.path.write_bytes((self.root / "loop-spec.md").read_bytes())
            return result

        with patch.object(loopctl, "_bound_contract_bytes", side_effect=replace_after_read):
            self.call(code=2)

    def test_same_reference_cannot_switch_between_fallback_and_local(self):
        doc = valid_v2()
        manifest = write_contract(self.root, doc)
        nested = self.root / "nested"
        nested.mkdir()
        self.path = nested / "ledger.yaml"
        doc["ledger"]["task_manifest"] = doc["ledger"]["loop_spec"]
        self.path.write_text(loop_yaml.dump_yaml(doc))
        read = loopctl._bound_contract_bytes

        def shadow_after_read(target, root, digest, label):
            result = read(target, root, digest, label)
            if label == "loop_spec":
                (nested / target.name).write_bytes(manifest.read_bytes())
            return result

        with patch.object(loopctl, "_bound_contract_bytes", side_effect=shadow_after_read):
            self.call(code=2)

    def test_read_only_and_drift(self):
        doc = valid_v2()
        manifest = write_contract(self.root, doc)
        self.path.write_text(loop_yaml.dump_yaml(doc))
        original = self.path.read_bytes()
        text = self.call()
        self.assertEqual(self.call(), text)
        self.assertEqual(json.loads(text)["result"], ["T1"])
        self.assertIn("```json", self.call("--format", "markdown"))
        self.assertEqual(self.path.read_bytes(), original)
        self.call("unknown", op="explain", code=2)
        manifest.write_bytes(manifest.read_bytes() + b"\n")
        self.call(code=2)

    def test_empty_history_and_interruption(self):
        doc = valid_v2()
        write_contract(self.root, doc)
        for sequence, tail in ((1, ""), (False, ""), (0, "fake")):
            doc["ledger"]["state_revision"].update(sequence=sequence, last_event_hash=tail)
            self.path.write_text(loop_yaml.dump_yaml(doc))
            self.call(code=2)
        doc["ledger"]["state_revision"].update(sequence=0, last_event_hash="")
        self.path.write_text(loop_yaml.dump_yaml(doc))
        before = self.path.read_bytes()
        with patch.object(task_graph, "project", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.call()
        self.assertEqual(self.path.read_bytes(), before)

    def test_migrated_optional_blocker_decision(self):
        from tests.test_loopctl import valid_v1

        contract = valid_v2()
        write_contract(self.root, contract)
        for extra, ready in (({}, True), ({"required_human_decision": ""}, True),
                             ({"required_human_decision": "confirm"}, False),
                             ({"reason": "pending"}, False)):
            with self.subTest(extra=extra):
                legacy = valid_v1()
                legacy["ledger"]["source_revision"].update(contract["ledger"]["source_revision"])
                legacy["tasks"][0]["blocker"] = {"kind": "none", "reason": "", **extra}
                doc, _ = loop_yaml.migrate_v1(
                    legacy, target_source_revision=contract["ledger"]["source_revision"],
                    loop_spec="loop-spec.md", task_manifest="task-manifest.yaml",
                )
                self.path.write_text(loop_yaml.dump_yaml(doc))
                self.assertEqual(json.loads(self.call())["result"], ["T1"] if ready else [])
                self.assertEqual(json.loads(self.call(op="blocked"))["result"],
                                 {} if ready else {"T1": ["recorded-blocker"]})

    def test_replayed_unblock(self):
        doc = valid_v2()
        manifest = write_contract(self.root, doc)
        definitions = loop_yaml.manifest_definitions(loop_yaml.load_yaml(manifest))
        state = loop_yaml.state_from_ledger(doc, definitions)
        for i, status in enumerate(("blocked", "ready")):
            payload = {"target_status": status}
            if not i:
                payload["blocker"] = {"kind": "test", "reason": "wait"}
            else:
                payload["evidence"] = {"blocker_resolved": True}
            event = {
                "sequence": i + 1, "event_id": status, "occurred_at": "2026-07-10T00:00:00Z",
                "actor": "maintainer", "type": "task_transition", "task_id": "T1",
                "idempotency_key": status, "expected_state_revision": i,
                "previous_event_hash": state["last_event_hash"], "payload": payload,
            }
            event["event_hash"] = loopctl.loop_core.calculate_event_hash(event)
            state, _ = loopctl.loop_core.replay_event(state, event)
            self.path.write_text(loop_yaml.dump_yaml(loop_yaml.update_ledger_view(doc, state)))
            self.assertEqual(json.loads(self.call())["result"], ["T1"] if i else [])

    def test_terminal_size_and_duplicate_materialization(self):
        doc, manifest = fixture(1)
        doc["tasks"][0]["status"] = "cancelled"
        manifest["tasks"][0]["scope"]["in"] = ["a" * 1025]
        with self.assertRaises(ValueError):
            query(doc, manifest, "validate")
        manifest["tasks"][0]["scope"]["in"] = ["a"]
        doc["claims"] = [
            {"task_id": "T0", "status": "active", "fencing_token": {"generation": 1}},
            {"task_id": "T0", "status": "released", "fencing_token": {"generation": 2}},
        ]
        with self.assertRaises(ValueError):
            query(doc, manifest, "ready")
        doc["claims"] = []
        doc["human_gates"] = [{"gate": "merge", "status": s} for s in ("pending", "satisfied")]
        with self.assertRaises(ValueError):
            query(doc, manifest, "ready")

    def test_terminal_ancestor(self):
        self.path, _, _ = completed_v2_contract(self.root)
        subprocess.run(["git", "-C", self.root, "commit", "--allow-empty", "-qm", "advance"], check=True)
        self.assertEqual(json.loads(self.call())["result"], [])

    def test_historical_claim_never_released(self):
        doc, _, _, _ = materialized_claim_contract(self.root)
        self.path.write_text(loop_yaml.dump_yaml(doc))
        for year, reason in ((2026, "claimed"), (2027, "expired-claim")):
            now = dt.datetime(year, 7, 10, 0, 1, tzinfo=dt.timezone.utc)
            with patch.object(loopctl, "_trusted_current_time", return_value=now):
                self.assertIn(reason, json.loads(self.call(op="blocked"))["result"]["T1"])
                self.assertEqual(json.loads(self.call())["result"], [])
        doc["claims"] = []
        self.path.write_text(loop_yaml.dump_yaml(doc))
        self.call(code=2)

    def test_bound_event_parent_must_stay_bound(self):
        for name in ("first", "second"):
            folder = self.root / name
            folder.mkdir()
            (folder / "event.yaml").write_text(name)
        alias = self.root / "events"
        alias.symlink_to(self.root / "first", target_is_directory=True)
        args = (alias / "event.yaml", alias, None, "apply-event event")
        self.assertEqual(loopctl._bound_contract_bytes(*args)[0], b"first")
        read = loopctl.os.read
        replacement = self.root / "other"
        replacement.symlink_to(self.root / "second", target_is_directory=True)

        def redirect(fd, size):
            chunk = read(fd, size)
            if chunk:
                replacement.replace(alias)
            return chunk

        with patch.object(loopctl.os, "read", side_effect=redirect):
            with self.assertRaisesRegex(ValueError, "root changed"):
                loopctl._bound_contract_bytes(*args)

    def test_contract_fallback_never_probes_through_links(self):
        doc = valid_v2()
        write_contract(self.root, doc)
        nested = self.root / "nested"
        nested.mkdir()
        self.path = nested / "ledger.yaml"
        folder = self.root / "specs"
        folder.mkdir()
        (folder / "loop-spec.md").write_bytes((self.root / "loop-spec.md").read_bytes())
        doc["ledger"]["loop_spec"] = "specs/loop-spec.md"
        self.path.write_text(loop_yaml.dump_yaml(doc))
        self.assertEqual(json.loads(self.call())["result"], ["T1"])
        with tempfile.TemporaryDirectory() as directory:
            outside = pathlib.Path(directory)
            (nested / "specs").symlink_to(outside, target_is_directory=True)
            missing = self.call(code=2)
            (outside / "loop-spec.md").write_text("private")
            self.assertEqual(self.call(code=2), missing)

    def test_symlink_and_wrong_branch(self):
        doc = valid_v2()
        write_contract(self.root, doc)
        source = self.root / "source.yaml"
        source.write_text(loop_yaml.dump_yaml(doc))
        self.path.symlink_to(source)
        self.call(code=2)
        self.path = source
        doc["ledger"]["source_revision"]["branch"] = "wrong"
        self.path.write_text(loop_yaml.dump_yaml(doc))
        self.call(code=2)
