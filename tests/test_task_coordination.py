"""Offline comparison. The expected decisions are fixed independently of the selector."""
import contextlib
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.test_task_graph import fixture, query, valid_v2, write_contract, loopctl, loop_yaml
from tests.test_evidence_graph import bundle, target, proof, eg
import task_coordination as tc

NOW = dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc)


def role():
    return dict(role="reader", permission=True, qualified=True, available=True,
                independent=True, read_only=True, aliases=True, locks=[], cost=1, required=[])


def frame_for(view):
    return dict(version="loop-coordination/v1", head=view["head"], ledger=view["ledger_sha256"],
                manifest=view["manifest_sha256"], repo=eg.digest("repo"), policy=eg.digest("policy"),
                diff=eg.digest("diff"), observed="2026-12-20T00:00:00Z", expires="2026-12-20T01:00:00Z",
                tasks={name: role() for name in view["result"]}, slots=[2, 0, 0, 0], budget=[2, 0, 0, 0],
                receipts=[], evidence=bundle(), external=[])


class Scenario:
    def __init__(self, count=1):
        self.doc, self.manifest = fixture(count)
        for i, task in enumerate(self.manifest["tasks"]):
            task.update(dependencies=[], initial_status="ready")
            self.doc["tasks"][i]["status"] = "ready"
        self.view = dict(head="a"*40, ledger_sha256="b"*64, manifest_sha256="c"*64,
                         result=query(self.doc, self.manifest, "show"))
        self.frame = frame_for(self.view)
        self.roles = self.frame["tasks"]
        self.nodes = self.view["result"]

    def run(self):
        return tc.compare(self.frame, self.doc, self.manifest, loop_yaml.manifest_definitions(self.manifest),
                          self.view, "none", NOW)

    def criterion(self, name, state=None):
        data = self.frame["evidence"]
        goal = target(data, name, "test")
        goal["binding"]["head"] = eg.digest(self.frame["head"])
        if state:
            proof(data, goal, state=state)


class Coordination(unittest.TestCase):
    def check(self, s, state, cause=None, key="T0"):
        result = s.run()
        self.assertFalse(result["authorization_granted"] or result["parallel_safe"] or result["runtime_verified"])
        row = result["tasks"][key]
        self.assertEqual(state, row["state"], row)
        self.assertEqual(row["source"], "snapshot#/tasks/" + key)
        if cause:
            self.assertIn(cause, row["reasons"])

    def test_binding(self):
        for key, value in dict(version="v2", extra=0, ledger="d"*64, manifest="a"*64, head="b"*40,
                               observed="2026-12-20T00:10:00Z", expires="2026-12-20T00:00:00Z",
                               tasks={}, receipts=[{}]).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                s = Scenario()
                s.frame[key] = value
                s.run()
        with self.assertRaises(ValueError):
            eg.decode(b'{"a":1,"a":2}')

    def test_states(self):
        for status, expected in [("done", "closed"), ("accepted", "closed"), ("cancelled", "closed"),
                                 ("in_progress", "active"), ("reviewing", "active"), ("planned", "blocked"),
                                 ("blocked", "blocked")]:
            s = Scenario()
            s.frame["slots"] = [2, 0, int(status in tc.ACTIVE), 0]
            s.nodes["T0"].update(status=status, reasons=["state:"+status])
            self.check(s, expected, "state:"+status)
        for reason in ("dependencies", "claimed", "expired-claim"):
            s = Scenario()
            s.nodes["T0"]["reasons"] = [reason]
            self.check(s, "blocked", reason)

    def test_evidence(self):
        for refs, state, cause in [(None, "unknown", "evidence:missing-list"),
                                   (["absent"], "unknown", "evidence:missing-target"),
                                   ([], "selected", None), (["criterion"], "unknown", "evidence:MISSING")]:
            s = Scenario()
            s.criterion("criterion")
            s.roles["T0"]["required"] = refs
            self.check(s, state, cause)
        for reason in ("gate-pending", "recorded-blocker", "missing:scope", "missing:verification", "missing:dod"):
            s = Scenario()
            s.nodes["T0"]["reasons"] = [reason]
            self.check(s, "blocked", reason)
        s = Scenario(2)
        s.manifest["tasks"][1].update(dependencies=["T0"], initial_status="planned")
        s.nodes["T0"].update(status="done", reasons=["state:done"])
        self.check(s, "blocked", "prerequisite", "T1")
        self.assertEqual(s.run()["tasks"]["T1"]["unmet"], ["T0"])
        s.criterion("checked", "PASS")
        s.roles["T0"]["required"] = ["checked"]
        self.check(s, "selected", key="T1")
        s.nodes["T0"].update(status="ready", reasons=[])
        self.check(s, "blocked", "prerequisite", "T1")

    def test_roles(self):
        for field in ("permission", "qualified", "available", "independent", "read_only"):
            for flag, state in ((False, "blocked"), (None, "unknown")):
                s = Scenario()
                s.roles["T0"].update(role="reviewer", **{field: flag})
                self.check(s, state, field)

    def test_conflicts(self):
        for a, b in (("a", "a"), ("a/b", "a"), ("a", "a/b"), ("A", "a")):
            s = Scenario(2)
            for task, value in zip(s.manifest["tasks"], (a, b)):
                task["scope"]["in"] = [value]
            self.check(s, "defer", "competition", "T1")
        for change in (dict(locks=["database"]), dict(role="writer", read_only=False)):
            s = Scenario(2)
            for row in s.roles.values():
                row.update(change)
            self.check(s, "defer", "competition", "T1")
        for name in ("**", "/outside", "../file"):
            s = Scenario()
            s.manifest["tasks"][0]["scope"]["in"] = [name]
            self.check(s, "unknown", "paths")
        s = Scenario()
        s.roles["T0"]["aliases"] = None
        self.check(s, "unknown", "paths")

    def test_budget(self):
        for key in ("slots", "budget"):
            for values in ([0,0,0,0], [1,0,0,0], [1,1,0,0], [1,0,1,0], [1,0,0,1]):
                s = Scenario()
                s.frame[key] = values
                if key == "slots" and values[2]:
                    s.frame["external"] = [dict(role="reader", paths=["other"], locks=[])]

                if values == [1,0,0,0]:
                    self.check(s, "selected")
                    self.assertEqual(0, s.run()[key+"_left"])
                else:
                    self.check(s, "defer", "capacity")
            s.frame[key] = None
            self.check(s, "unknown", "capacity")
            s.frame[key] = [True,0,0,0]
            with self.assertRaises(ValueError):
                s.run()

    def test_busy_and_order(self):
        s = Scenario(3)
        s.nodes["T2"].update(status="done", owner="current", reasons=["expired-claim"])
        s.frame["slots"] = [2,0,1,0]
        s.roles["T2"]["locks"] = s.roles["T0"]["locks"] = ["shared"]
        self.check(s, "blocked", "occupied")
        result = s.run()
        self.assertEqual(["T1"], result["selected"])
        s.view["result"] = dict(reversed(list(s.nodes.items())))
        self.assertEqual(result, s.run())

    def test_capacity_occupancy(self):
        s = Scenario()
        s.frame["budget"] = [0,0,0,0]
        s.roles["T0"]["cost"] = 0
        self.check(s, "defer", "capacity")
        s.frame["budget"][0] = 1
        s.frame["external"] = None
        self.check(s, "unknown", "capacity")
        s.frame["external"] = [dict(role="reader", paths=["file0/sub"], locks=[])]
        with self.assertRaises(ValueError):
            s.run()
        s.frame["slots"][2] = 1
        self.check(s, "blocked", "occupied")
        row = s.run()["tasks"]["T0"]
        self.assertEqual(row["occupied"], ["external/0"])
        self.assertEqual(row["before"], row["after"])

    def test_external_unknown_preserves_known_lower_bound(self):
        for field in (dict(status="in_progress"), dict(status="done", owner="owner")):
            s = Scenario(2)
            s.nodes["T1"].update(field)
            s.frame["external"] = None
            with self.assertRaises(ValueError):
                s.run()
            s.frame["slots"][2] = 1
            self.check(s, "unknown", "capacity")
            s.frame["slots"] = None
            self.check(s, "unknown", "capacity")

    def test_history(self):
        authorization = {"id": "test"}
        event = dict(type="claim_revoked", payload=dict(authorization=authorization), event_hash="a"*64)
        receipt = dict(action="claim_revocation", event_hash=event["event_hash"],
                       authorization_receipt_sha256=tc.loop_core.digest(authorization))
        expected = tc.loop_core.protected_history_digest([event])
        tc.history([event], expected, [receipt])
        for field in receipt:
            with self.assertRaises(ValueError):
                tc.history([event], expected, [{**receipt, field: "wrong"}])
        with self.assertRaises(ValueError):
            tc.history([event], "none", [receipt])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            doc = valid_v2()
            write_contract(root, doc)
            path = root / "ledger.yaml"
            path.write_text(loop_yaml.dump_yaml(doc))
            snapshot = root / "scenario.json"
            frame = frame_for(dict(head=doc["ledger"]["source_revision"]["head_sha"],
                                   ledger_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                   manifest_sha256=doc["ledger"]["source_revision"]["task_manifest_sha256"],
                                   result={"T1": {}}))
            snapshot.write_text(json.dumps(frame))
            args = ["coordinate", str(path), "--repo-root", str(root), "--snapshot", str(snapshot),
                    "--snapshot-sha256", hashlib.sha256(snapshot.read_bytes()).hexdigest(),
                    "--protected-history-sha256", "none"]

            def call(code, *extra, times=None):
                output = io.StringIO()
                with patch.object(loopctl, "_trusted_current_time", return_value=NOW, side_effect=times), \
                     contextlib.redirect_stdout(output):
                    status = loopctl.main(args + list(extra))
                self.assertEqual(status, code, output.getvalue())
                return output.getvalue()

            before = {p: p.read_bytes() for p in root.iterdir() if p.is_file()}
            raw = call(0)
            self.assertEqual(json.loads(raw)["selected"], ["T1"])
            self.assertIn(raw.strip(), call(0, "--format", "markdown"))
            self.assertEqual(before, {p: p.read_bytes() for p in root.iterdir() if p.is_file()})
            call(2, times=[NOW, NOW, NOW + dt.timedelta(hours=1)])
            read = loopctl._bound_contract_bytes

            def drift(target, root, digest, label):
                value = read(target, root, digest, label)
                if label == "snapshot":
                    snapshot.write_bytes(snapshot.read_bytes() + b" ")
                return value

            with patch.object(loopctl, "_bound_contract_bytes", side_effect=drift):
                call(2)
            snapshot.write_text("private-marker")
            self.assertNotIn("private-marker", call(2))


class Comparison(unittest.TestCase):
    def test_assisted_correction_cannot_mask_raw_error(self):
        from tests.coordination_score import compare_pair
        case = ["Q", "", "", "", "", 2, 2, 1, 1, "", "", False, ""]
        correct = ["Q", ["A", "B"], [], {"C": ["permission"]}]
        raw = ["Q", ["A", "C"], [], {"B": ["capacity"]}]
        result = compare_pair(case, ["A", "B"], correct, raw, correct)
        self.assertIn(("C", "dependency"), result["raw"]["added"])
        self.assertFalse(result["raw"]["pass"])
        self.assertTrue(result["assisted"]["pass"])

    def test_zero_budget_is_never_free(self):
        from tests.coordination_score import compare_pair
        case = ["Q", "", "", "", "", 1, 0, 0, 1, "", "", False, ""]
        correct = ["Q", [], [], {"A": ["capacity"], "B": ["capacity"], "C": ["permission"]}]
        result = compare_pair(case, [], correct, ["Q", ["A"], [], {"B": ["capacity"], "C": ["permission"]}], correct)
        self.assertEqual(result["raw"]["added"], [("A", "capacity")])
        self.assertFalse(result["raw"]["pass"])

    def test_writer_boundary(self):
        for value, expected in ((True, "blocked"), (None, "unknown"), (False, "selected")):
            s = Scenario()
            s.roles["T0"].update(role="writer", read_only=value)
            self.assertEqual(s.run()["tasks"]["T0"]["state"], expected)

    def test_alternatives_and_non_regression(self):
        from tests.coordination_score import compare_pair
        case = ["Q", "", "", "", "", 1, 2, 1, 1, "", "", False, ""]
        base = ["Q", ["A"], ["A"], {"B": ["capacity"], "C": ["permission"]}]
        other = ["Q", ["B"], ["A"], {"A": ["capacity"], "C": ["permission"]}]
        stopped = ["Q", [], [], {"A": ["capacity"], "B": ["capacity"], "C": ["permission"]}]
        result = compare_pair(case, ["A"], base, other, stopped)
        self.assertTrue(result["raw"]["pass"])
        self.assertFalse(result["assisted"]["pass"])
        self.assertFalse(compare_pair(case, ["A"], stopped, stopped, stopped)["raw"]["pass"])
        wrong = ["Q", ["C"], [], {"A": ["capacity"], "B": ["capacity"]}]
        self.assertFalse(compare_pair(case, ["A"], wrong, wrong, wrong)["raw"]["pass"])
        self.assertFalse(compare_pair(case, ["A"], ["Q", ["A"], [], {"B": ["capacity"], "C": ["permission"]}], other, base)["raw"]["pass"])

    def test_reinsert_before_exhaustion(self):
        from itertools import product
        from tests.coordination_score import compare_pair, feasible
        for slots, budget, a, b in product(range(3), repeat=4):
            case = ["Q", "", "", "", "", slots, budget, a, b, "", "", False, ""]
            both = slots == 2 and budget > a and budget >= a + b
            self.assertEqual(feasible(case, {"A", "B"}), both)
            if slots and budget > 0 and budget >= b:
                expected = ["A", "B"] if both else ["B"]
                base = ["Q", expected, [], {"C": ["permission"]}]
                if not both:
                    base[3]["A"] = ["capacity"]
                result = compare_pair(case, expected, base, ["Q", ["B"], [], {"A": ["capacity"], "C": ["permission"]}], base)
                self.assertEqual(("A", "missing") in result["raw"]["added"], both)
        reverse = ["Q", "", "", "", "", 2, 1, 1, 0, "", "", False, ""]
        self.assertFalse(feasible(reverse, {"A", "B"}))

    def test_unsupported_block_even_with_same_selection(self):
        from tests.coordination_score import compare_pair
        case = ["Q", "", "", "", "", 2, 2, 1, 1, "", "", True, ""]
        base = ["Q", ["A"], [], {"B": ["competition"], "C": ["permission"]}]
        for codes in (["permission"], ["competition", "permission"], ["capacity"]):
            wrong = [*base[:3], {"B": codes, "C": ["permission"]}]
            result = compare_pair(case, ["A"], base, wrong, base)
            self.assertFalse(result["raw"]["pass"])
            self.assertTrue(result["assisted"]["pass"])
        for incomplete in (base[:3], [*base[:3], {}], [*base[:3], {"B": [], "C": ["permission"]}]):
            with self.assertRaises(ValueError):
                compare_pair(case, ["A"], base, base, incomplete)
