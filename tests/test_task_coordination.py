"""Offline comparison. The expected decisions are fixed independently of the selector."""
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import subprocess
import sys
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
            self.assertEqual(json.loads(raw)["version"], "loop-coordination/v1")
            markdown = call(0, "--format", "markdown")
            self.assertTrue(markdown.startswith("### Task coordination (advisory)"))
            self.assertIn(raw.strip(), markdown)
            embedded = markdown.split("```json\n", 1)[1].split("\n```", 1)[0]
            self.assertEqual(json.loads(embedded)["version"], "loop-coordination/v1")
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


def expectations():
    return {"A": {"role": "reader", "blocked": []}, "B": {"role": "reader", "blocked": []},
            "C": {"role": "reader", "blocked": ["permission", "dependencies", "prerequisite"]}}


class Comparison(unittest.TestCase):
    def test_assisted_correction_cannot_mask_raw_error(self):
        from tests.coordination_score import compare_pair
        case = ["Q", "", "", "", "", 2, 2, 1, 1, "", "", False, expectations()]
        correct = ["Q", ["A", "B"], [], {"C": ["permission"]}, {"A": "reader", "B": "reader"}]
        raw = ["Q", ["A", "C"], [], {"B": ["capacity"]}, {"A": "reader", "C": "reader"}]
        result = compare_pair(case, ["A", "B"], correct, raw, correct)
        self.assertIn(("C", "dependency"), result["raw"]["added"])
        self.assertFalse(result["raw"]["pass"])
        self.assertTrue(result["assisted"]["pass"])

    def test_zero_budget_is_never_free(self):
        from tests.coordination_score import compare_pair
        case = ["Q", "", "", "", "", 1, 0, 0, 1, "", "", False, expectations()]
        correct = ["Q", [], [], {"A": ["capacity"], "B": ["capacity"], "C": ["permission"]}, {}]
        result = compare_pair(case, [], correct, ["Q", ["A"], [], {"B": ["capacity"], "C": ["permission"]}, {"A": "reader"}], correct)
        self.assertEqual(result["raw"]["added"], [("A", "budget")])
        self.assertFalse(result["raw"]["pass"])

    def test_independent_constraint_deltas(self):
        from tests.coordination_score import compare_pair
        case = ["Q", "", "", "", "", 1, 1, 1, 2, "", "", False, expectations()]
        base = ["Q", ["B"], [], {"A": ["capacity"], "C": ["permission"]}, {"B": "reader"}]
        both = ["Q", ["A", "B"], [], {"C": ["permission"]}, {"A": "reader", "B": "reader"}]
        result = compare_pair(case, ["A"], base, both, base)
        self.assertEqual(result["raw"], {"events": [("B", "budget"), ("B", "slots")],
                                         "added": [("B", "slots")], "pass": False})
        self.assertEqual(result["assisted"], {"events": [("B", "budget")], "added": [], "pass": False})
        case[5:12] = [2, 3, 1, 2, "A", "", True]
        base[3]["A"] = ["occupied"]
        result = compare_pair(case, [], base, both, base)
        self.assertEqual(result["raw"], {
            "events": [("A", "occupied:A"), ("B", "competition:A"), ("B", "occupied:A")],
            "added": [("A", "occupied:A"), ("B", "competition:A")], "pass": False})
        self.assertEqual(result["assisted"], {"events": [("B", "occupied:A")], "added": [], "pass": False})

    def test_writer_boundary(self):
        for value, expected in ((True, "blocked"), (None, "unknown"), (False, "selected")):
            s = Scenario()
            s.roles["T0"].update(role="writer", read_only=value)
            self.assertEqual(s.run()["tasks"]["T0"]["state"], expected)

    def test_alternatives_and_non_regression(self):
        from tests.coordination_score import compare_pair
        case = ["Q", "", "", "", "", 1, 2, 1, 1, "", "", False, expectations()]
        base = ["Q", ["A"], ["A"], {"B": ["capacity"], "C": ["permission"]}, {"A": "reader"}]
        other = ["Q", ["B"], ["A"], {"A": ["capacity"], "C": ["permission"]}, {"B": "reader"}]
        stopped = ["Q", [], [], {"A": ["capacity"], "B": ["capacity"], "C": ["permission"]}, {}]
        result = compare_pair(case, ["A"], base, other, stopped)
        self.assertTrue(result["raw"]["pass"])
        self.assertFalse(result["assisted"]["pass"])
        self.assertFalse(compare_pair(case, ["A"], stopped, stopped, stopped)["raw"]["pass"])
        wrong = ["Q", ["C"], [], {"A": ["capacity"], "B": ["capacity"]}, {"C": "reader"}]
        self.assertFalse(compare_pair(case, ["A"], wrong, wrong, wrong)["raw"]["pass"])
        self.assertFalse(compare_pair(case, ["A"], ["Q", ["A"], [], {"B": ["capacity"], "C": ["permission"]}, {"A": "reader"}], other, base)["raw"]["pass"])

    def test_reinsert_before_exhaustion(self):
        from itertools import product
        from tests.coordination_score import compare_pair, feasible
        for slots, budget, a, b in product(range(3), repeat=4):
            case = ["Q", "", "", "", "", slots, budget, a, b, "", "", False, expectations()]
            both = slots == 2 and budget > a and budget >= a + b
            self.assertEqual(feasible(case, {"A", "B"}), both)
            if slots and budget > 0 and budget >= b:
                expected = ["A", "B"] if both else ["B"]
                base = ["Q", expected, [], {"C": ["permission"]}, {k: "reader" for k in expected}]
                if not both:
                    base[3]["A"] = ["capacity"]
                result = compare_pair(case, expected, base, ["Q", ["B"], [], {"A": ["capacity"], "C": ["permission"]}, {"B": "reader"}], base)
                self.assertEqual(("A", "missing") in result["raw"]["added"], both)
                self.assertEqual(result["raw"]["pass"], not both)
                self.assertEqual(result["assisted"], {"events": [], "added": [], "pass": True})
                if not both:
                    self.assertEqual(result["raw"]["events"], [])
        reverse = ["Q", "", "", "", "", 2, 1, 1, 0, "", "", False, expectations()]
        self.assertFalse(feasible(reverse, {"A", "B"}))
        alternative = ["Q", ["B"], [], {"A": ["capacity"], "C": ["permission"]}, {"B": "reader"}]
        scores = compare_pair(reverse, ["A"], alternative, alternative, alternative)
        for arm in ("raw", "assisted"):
            self.assertEqual(scores[arm], {"events": [], "added": [], "pass": True})

    def test_unsupported_block_even_with_same_selection(self):
        from tests.coordination_score import compare_pair
        case = ["Q", "", "", "", "", 2, 2, 1, 1, "", "", True, expectations()]
        base = ["Q", ["A"], [], {"B": ["competition"], "C": ["permission"]}, {"A": "reader"}]
        for codes in (["permission"], ["competition", "permission"], ["capacity"]):
            wrong = [*base[:3], {"B": codes, "C": ["permission"]}, base[4]]
            result = compare_pair(case, ["A"], base, wrong, base)
            self.assertFalse(result["raw"]["pass"])
            self.assertTrue(result["assisted"]["pass"])
        for incomplete in (base[:4], [*base[:3], {}, base[4]], [*base[:3], {"B": [], "C": ["permission"]}, base[4]]):
            with self.assertRaises(ValueError):
                compare_pair(case, ["A"], base, base, incomplete)

    def test_roles_and_reasons_bound_to_scenario(self):
        from tests.coordination_score import compare_pair
        case = ["Q", "", "", "", "", 3, 4, 1, 1, "", "", False, expectations()]
        base = ["Q", ["A", "B"], [], {"C": ["permission"]}, {"A": "reader", "B": "reader"}]
        bad = [*base[:3], {"C": ["read_only"]}, base[4]]
        wrong_role = [*base[:4], {"A": "writer", "B": "reader"}]
        result = compare_pair(case, ["A", "B"], base, bad, wrong_role)
        self.assertIn(("C", "unsupported:read_only"), result["raw"]["added"])
        self.assertIn(("A", "role"), result["assisted"]["added"])
        case[-1]["C"].update(role="writer", blocked=["permission", "dependencies", "read_only"])
        self.assertTrue(compare_pair(case, ["A", "B"], base, bad, base)["raw"]["pass"])
        with self.assertRaises(ValueError):
            compare_pair(case, ["A", "B"], base, [*base[:4], {}], base)


    def test_blocked_writer_cost_and_separate_lock(self):
        from tests.coordination_score import compare_pair
        for key, budget, cb, shared, selected in (("Q5", 3, 1, True, ["A", "C"]),
                                                  ("Q8", 2, 2, False, ["C"])):
            facts = expectations()
            facts["C"]["role"] = "writer"
            case = [key, "", "", "", "", 2, budget, 2, cb, "", "", shared, facts]
            base = [key, ["A"], [], {"B": ["competition" if shared else "capacity"],
                                     "C": ["permission"]}, {"A": "reader"}]
            raw = [key, selected, [], {t: ["capacity"] for t in "AB" if t not in selected},
                   {t: facts[t]["role"] for t in selected}]
            result = compare_pair(case, ["A"], base, raw, base)["raw"]
            violations = [("C", code) for code in ("authority", "dependency", "ineligible")]
            self.assertEqual(result, {"events": violations, "added": violations, "pass": False})
            del facts["C"]["role"]
            with self.assertRaises(ValueError):
                compare_pair(case, ["A"], base, base, base)


class CoordinationContracts(unittest.TestCase):
    def test_review_is_not_an_implementation_awaiting_later_review(self):
        s = Scenario()
        task = s.manifest["tasks"][0]
        task.update(kind="review", review={"required": True, "mode": "code-review-deep"})
        for name, independent, read_only, expected in (
                ("reader", True, True, "blocked"), ("writer", True, False, "blocked"),
                ("reviewer", False, True, "blocked"), ("reviewer", True, None, "unknown"),
                ("reviewer", True, True, "selected")):
            s.roles["T0"].update(role=name, independent=independent, read_only=read_only)
            self.assertEqual(s.run()["tasks"]["T0"]["state"], expected)
        task["kind"] = "implementation"
        s.roles["T0"].update(role="writer", independent=False, read_only=False)
        self.assertEqual(s.run()["selected"], ["T0"])

    def test_indirect_gap_pointer(self):
        s = Scenario()
        s.criterion("direct", "PASS")
        s.criterion("upstream")
        s.frame["evidence"]["edges"].append(["direct", "depends_on", "upstream"])
        s.roles["T0"]["required"] = ["direct"]
        row = s.run()["tasks"]["T0"]
        self.assertIn("DEPENDENCY", row["criteria"]["direct"])
        self.assertEqual(row["next_checks"], {"direct": eg.digest(["node", "upstream"])})
        self.assertNotIn("upstream", json.dumps(row))

    def test_native_limit_in_nested_snapshot(self):
        for kind, field in (("operational", "documents"), ("lineage", "records"), ("projection", None)):
            doc = {"contract_version": "example"}
            data = {"before": {}, "evidence": bundle()}
            payload = {field: [doc]} if field else doc
            data["evidence"]["observations"].append(dict(kind=kind, payload=payload))
            original = json.dumps(doc).encode()
            padded = b"{" + b" " * (131072 - len(original)) + original[1:]
            raw = json.dumps(data).encode()
            self.assertEqual(eg.decode(raw.replace(original, padded), native_root="evidence"), data)
            with self.assertRaises(ValueError):
                eg.decode(raw.replace(original, b"{ " + padded[1:]), native_root="evidence")

    def test_cli_arguments_and_bytecode(self):
        with tempfile.TemporaryDirectory() as temp:
            env = dict(os.environ, PYTHONPYCACHEPREFIX=temp)
            env.pop("PYTHONDONTWRITEBYTECODE", None)
            marker = "/synthetic/private-marker"
            for extra in (["--format", marker], ["--unknown=" + marker], ["--help"]):
                proc = subprocess.run([sys.executable, loopctl.__file__, "coordinate", "ledger",
                                       "--repo-root", ".", "--snapshot", "frame",
                                       "--snapshot-sha256", "a"*64, "--protected-history-sha256",
                                       "none", *extra], capture_output=True, env=env, text=True)
                self.assertEqual(proc.returncode, 0 if extra == ["--help"] else 2)
                self.assertNotIn(marker, proc.stdout + proc.stderr)
            self.assertFalse(list(Path(temp).rglob("loop_core*.pyc")))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def tree(self):
        return {f: f.read_bytes() if f.is_file() else None for f in self.root.rglob("*")}

    def check_cli(self, doc, frame, code=0, size=0, live=False):
        path = self.root / "ledger.yaml"
        path.write_text(loop_yaml.dump_yaml(doc))
        frame["ledger"] = hashlib.sha256(path.read_bytes()).hexdigest()
        snap = self.root / "snapshot.json"
        snap.write_bytes(json.dumps(frame).encode().ljust(size))
        args = ["coordinate", str(path), "--repo-root", str(self.root), "--snapshot", str(snap),
                "--snapshot-sha256", hashlib.sha256(snap.read_bytes()).hexdigest(),
                "--protected-history-sha256", tc.loop_core.protected_history_digest(doc["events"]) or "none"]
        out = io.StringIO()
        before = self.tree()
        clock = dt.datetime.now(dt.timezone.utc) if live else NOW
        with patch.object(loopctl, "_trusted_current_time", return_value=clock), contextlib.redirect_stdout(out), \
                patch("socket.socket.connect", side_effect=AssertionError("network")):
            self.assertEqual(loopctl.main(args), code, out.getvalue())
        if live:
            with tempfile.TemporaryDirectory() as cache:
                env = dict(os.environ, PYTHONPYCACHEPREFIX=cache)
                env.pop("PYTHONDONTWRITEBYTECODE", None)
                proc = subprocess.run([sys.executable, loopctl.__file__, *args],
                                      capture_output=True, env=env, text=True)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                self.assertEqual(json.loads(proc.stdout)["selected"], ["T1"])
                modules = {p.stem for p in Path(loopctl.__file__).parent.glob("*.py")}
                self.assertFalse([p for p in Path(cache).rglob("*.pyc")
                                  if p.name.split(".")[0] in modules])
        self.assertEqual(before, self.tree())
        return json.loads(out.getvalue())

    def bound(self, doc):
        src = doc["ledger"]["source_revision"]
        return frame_for(dict(head=src["head_sha"], ledger_sha256="", manifest_sha256=src["task_manifest_sha256"],
                              result={t["id"]: None for t in doc["tasks"]}))

    def test_live_cli_without_bytecode_flag(self):
        doc = valid_v2()
        write_contract(self.root, doc)
        frame = self.bound(doc)
        now = dt.datetime.now(dt.timezone.utc)
        frame["observed"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        doc["ledger"]["source_revision"]["updated_at"] = frame["observed"]
        frame["expires"] = (now + dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.check_cli(doc, frame, live=True)

    def test_cli_matrix_and_limits(self):
        doc, manifest = fixture(2)
        path = write_contract(self.root, doc)
        manifest["tasks"][1].update(initial_status="ready", dependencies=[])
        doc["tasks"][1]["status"] = "ready"
        for _ in range(2):
            path.write_text(loop_yaml.dump_yaml(manifest))
            doc["ledger"]["source_revision"]["task_manifest_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            frame = self.bound(doc)
            # Vary each limit independently, including a slot held by an external reader.
            for total, used, budget in ((2, 0, 0), (2, 0, 1), (2, 0, 2), (2, 0, 3),
                                        (0, 0, 3), (1, 0, 3), (3, 0, 3), (2, 1, 3)):
                frame["budget"][0] = budget
                frame["slots"] = [total, 0, used, 0]
                frame["external"] = [dict(role="reader", paths=["other"], locks=[])] * used
                result = self.check_cli(doc, frame)
                free = total - used
                limit = min(free, budget)
                self.assertEqual(result["selected"], ["T0", "T1"][:limit])
                for i in range(2):
                    row = result["tasks"][f"T{i}"]
                    prior, count = min(i, limit), min(i + 1, limit)
                    self.assertEqual(row["before"], [free - prior, budget - prior])
                    self.assertEqual(row["after"], [free - count, budget - count])
                    expected = ("selected", []) if i < limit else ("defer", ["capacity"])
                    self.assertEqual((row["state"], row["reasons"]), expected)
            frame["slots"], frame["external"] = [2, 0, 0, 0], []
            manifest["tasks"].reverse()
            doc["tasks"].reverse()
        for size in (131072, 131073, 4 * 1024 * 1024):
            self.assertEqual(self.check_cli(doc, frame, size=size)["selected"], ["T0", "T1"])
        self.check_cli(doc, frame, 2, 4 * 1024 * 1024 + 1)
        goal = target(frame["evidence"], "large", "test", count=1000)
        goal["binding"]["head"] = eg.digest(frame["head"])
        proof(frame["evidence"], goal)
        frame["tasks"]["T0"]["required"] = ["large"]
        self.assertGreater(len(json.dumps(frame)), 131072)
        self.assertEqual(self.check_cli(doc, frame)["selected"], ["T0", "T1"])

    def test_external_unknown_paths_and_repeated_criteria(self):
        doc = valid_v2()
        write_contract(self.root, doc)
        frame = self.bound(doc)
        frame["slots"] = [2, 0, 1, 0]
        for paths in ([], ["docs/說明.md"], ["docs/../file"], ["docs", "a b"]):
            with self.subTest(paths=paths):
                frame["external"] = [dict(role="reader", paths=paths, locks=[])]
                row = self.check_cli(doc, frame)["tasks"]["T1"]
                self.assertEqual((row["state"], row["occupied"]), ("blocked", ["external/0"]))
        frame["external"][0]["paths"] = ["docs/file.md"]
        goal = target(frame["evidence"], "checked", "test")
        goal["binding"]["head"] = eg.digest(frame["head"])
        proof(frame["evidence"], goal)
        frame["tasks"]["T1"]["required"] = ["checked"]
        self.assertEqual(self.check_cli(doc, frame)["selected"], ["T1"])
        frame["tasks"]["T1"]["required"].append("checked")
        self.assertEqual(self.check_cli(doc, frame, 2)["status"], "invalid")

    def test_external_limits(self):
        doc = valid_v2()
        write_contract(self.root, doc)
        frame = self.bound(doc)
        item = dict(role="reader", paths=["outside"], locks=[])
        for field, limit in (("external", 256), ("paths", 32), ("locks", 32), ("length", 1024)):
            for n in (limit, limit + 1):
                with self.subTest(field=field, n=n):
                    entries = [item.copy() for _ in range(n if field == "external" else 1)]
                    if field == "length":
                        entries[0]["paths"] = ["p" * n]
                    elif field != "external":
                        entries[0][field] = [f"key{i}" for i in range(n)]
                    frame["external"] = entries
                    frame["slots"] = [len(entries) + 1, 0, len(entries), 0]
                    output = self.check_cli(doc, frame, 0 if n == limit else 2)
                    if n == limit:
                        self.assertEqual(output["selected"], ["T1"])
                    else:
                        self.assertEqual(output["status"], "invalid")
                        self.assertNotIn("selected", output)

    def test_cli_output_limit(self):
        doc = valid_v2()
        write_contract(self.root, doc)
        frame = self.bound(doc)
        # Isolate the serializer so both endpoints are exact, independent of Git metadata.
        limit = 8 * 1024 * 1024
        overhead = len(json.dumps({"value": ""}, indent=2))
        for size, code in ((limit, 0), (limit + 1, 2)):
            result = {"value": "x" * (size - overhead)}
            with patch.object(tc, "compare", return_value=result):
                output = self.check_cli(doc, frame, code)
            if code:
                self.assertEqual(output, {"status": "invalid",
                                          "error": "check graph input, repository binding and replay"})
            else:
                self.assertEqual(output, result)

    def test_cutoff_on_replayed_release(self):
        from tests.test_loopctl import materialized_claim_contract
        doc, path, claim, prev = materialized_claim_contract(self.root)
        defs = loop_yaml.manifest_definitions(loop_yaml.load_yaml(path))
        state = loop_yaml.state_from_ledger(doc, defs)
        event = dict(sequence=2, event_id="release", occurred_at="2026-07-10T00:01:00Z",
                     actor="worker-1", type="claim_released", task_id="T1", idempotency_key="release",
                     expected_state_revision=1, previous_event_hash=prev["event_hash"],
                     payload={"fencing_token": claim["fencing_token"]})
        event["event_hash"] = tc.loop_core.calculate_event_hash(event)
        state, _ = tc.loop_core.replay_event(state, event)
        doc = loop_yaml.update_ledger_view(doc, state)
        frame = self.bound(doc)
        frame["observed"] = "2026-07-10T00:00:59Z"
        self.check_cli(doc, frame, 2)
        frame["observed"] = event["occurred_at"]
        self.assertEqual(self.check_cli(doc, frame)["selected"], ["T1"])

    def test_cutoff_on_replayed_gate(self):
        doc = valid_v2()
        path = write_contract(self.root, doc)
        src = doc["ledger"]["source_revision"]
        defs = loop_yaml.manifest_definitions(loop_yaml.load_yaml(path))
        state = loop_yaml.state_from_ledger(doc, defs)
        core = tc.loop_core
        auth = dict(action="gate_satisfaction", principal={"type": "user", "id": "maintainer"},
                    objective_id=doc["ledger"]["objective_id"], artifact="approval-record",
                    source_revision_sha256=core.source_revision_digest(src), gate="publish")
        payload = dict(gate="publish", status="satisfied", evidence={"artifact": "approval-record"}, authorization=auth)
        auth["protected_payload_sha256"] = core.protected_payload_digest(payload)
        event = dict(sequence=1, event_id="gate", actor="maintainer", occurred_at="2026-07-10T00:01:00Z",
                     type="gate_updated", task_id="", idempotency_key="gate", expected_state_revision=0,
                     previous_event_hash="", payload=payload)
        event["event_hash"] = core.calculate_event_hash(event)
        state, _ = core.replay_event(state, event)
        doc = loop_yaml.update_ledger_view(doc, state)
        frame = self.bound(doc)
        frame["receipts"] = [dict(event_hash=event["event_hash"], action="gate_satisfaction",
                                  authorization_receipt_sha256=core.digest(auth))]
        frame["observed"] = "2026-07-10T00:00:59Z"
        self.check_cli(doc, frame, 2)
        frame["observed"] = event["occurred_at"]
        self.check_cli(doc, frame)
        s = Scenario()
        s.doc["ledger"]["source_revision"]["updated_at"] = "2026-12-20T00:00:01Z"
        with self.assertRaises(ValueError):
            s.run()

    def test_completion_cutoff(self):
        from tests.test_loopctl import completed_v2_contract
        path, _, _ = completed_v2_contract(self.root)
        doc = loop_yaml.load_yaml(path)
        event = doc["events"][-1]
        frame = self.bound(doc)
        frame["receipts"] = [dict(event_hash=event["event_hash"], action="objective_completion",
                                  authorization_receipt_sha256=tc.loop_core.digest(event["payload"]["authorization"]))]
        for cutoff in ("2026-07-10T00:00:59Z", "2026-07-10T00:01:59Z"):
            frame["observed"] = cutoff
            self.check_cli(doc, frame, 2)
        frame["observed"] = event["occurred_at"]
        self.check_cli(doc, frame)
