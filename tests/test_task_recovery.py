"""Independent expected recovery decisions and differential checks."""
import contextlib
import hashlib
import io
import json
import unittest
from unittest.mock import patch

from tests import test_task_coordination as base
from tests.test_task_coordination import Scenario, NOW, tc, eg, loop_yaml, loopctl
import task_recovery as recovery


def scenario(n=3):
    s = Scenario(n)
    s.frame["slots"][0] = s.frame["budget"][0] = 4
    return s


def events(*steps):
    result = []
    attempt = None
    for i, step in enumerate(steps, 1):
        data = {"receipt": eg.digest(i)}
        if step in ("success", "partial", "absent", "unknown", "attempt"):
            for field in ("destination", "subject", "target", "intent", "content"):
                data[field] = eg.digest(field)
            data["members"] = ["A", "B"]
            data["operation"] = "O"
            if step == "attempt":
                del data["receipt"]
                attempt = f"E{i}"
            else:
                data["completed"] = {"partial": ["A"], "success": ["A", "B"]}.get(step, [])
                data.update(attempt=attempt, outcome=step)
                step = "readback"
        else:
            data["owner"] = "A"
            if step in ("lost", "timeout", "interrupted"):
                data.update(paths=["file0"], locks=[])
            if step == "handoff":
                data["successor"] = "B"
        result.append(dict(id=f"E{i}", sequence=i, at="2026-12-20T00:00:00Z",
                           task="T0", kind=step, data=data))
    return result


def run(s, history=(), before=None, tail=None, now=NOW):
    closed = {k: s.roles[k]["role"] for k, node in s.nodes.items() if node["status"] in ("done", "accepted")}
    packet = dict(original_roles=getattr(s, "original_roles", closed),
                  version=recovery.VERSION, snapshot=eg.digest(s.frame),
                  events=list(history), before=before, pending=getattr(s, "pending", {}), deadlines={
                      item["id"]: getattr(s, "deadlines", {}).get(item["id"])
                      for item in s.frame["evidence"]["targets"]})
    if tail is None:
        tail = eg.digest(list(dict.fromkeys(map(eg.digest, history))))
    return tc.compare(s.frame, s.doc, s.manifest, loop_yaml.manifest_definitions(s.manifest),
                      s.view, "none", now, recovery=(packet, tail))


def full_reference(s, history, now=NOW):
    """Independent full solution for the fixtures' flat paths and unit costs only."""
    tasks = {t["id"]: t for t in s.manifest["tasks"]}
    roles = s.frame["tasks"]
    pending = getattr(s, "pending", {})
    operations, occupied = {}, {}
    unique = {}
    for event in history:
        if unique.setdefault(event["id"], event) != event:
            raise ValueError("conflicting fixture event")
    for event in unique.values():
        name, data = event["task"], event["data"]
        if event["kind"] in {"attempt", "readback"}:
            operations[name, data["operation"]] = data.get("outcome", "unknown")
        elif event["kind"] == "handoff":
            del occupied[name]
        elif "paths" in data:
            occupied[name] = data
    graph = s.frame["evidence"]
    valid = {r["target"] for r in graph["receipts"] if r["state"] == "PASS"
             and r["binding"]["head"] == eg.digest(s.frame["head"])}
    for key, deadline in getattr(s, "deadlines", {}).items():
        if deadline and base.dt.datetime.fromisoformat(deadline) <= now:
            valid.discard(key)
    for _ in graph["edges"]:
        for a, relation, b in graph["edges"]:
            if relation == "depends_on" and b not in valid:
                valid.discard(a)
    # Handoff releases the historical claim only. Rebuild current occupancy separately.
    active = {k for k, node in s.nodes.items() if node["status"] in ("in_progress", "reviewing")}
    claimed = {k for k, node in s.nodes.items()
               if node["owner"] or {"claimed", "expired-claim"}.intersection(node["reasons"])}
    busy = active | claimed | set(occupied)
    paths, locks = {}, {}
    for name, task in tasks.items():
        current = task["scope"]["in"]
        held = occupied.get(name, {})
        prior = held.get("paths", current)
        paths[name] = set(current + prior) if current and prior and not any(" " in x for x in prior) else set()
        locks[name] = set(roles[name]["locks"] + held.get("locks", []))

    def conflict(a, b):
        return (not paths[a] or not paths[b] or bool(paths[a] & paths[b] or locks[a] & locks[b])
                or roles[a]["role"] == roles[b]["role"] == "writer")

    holders = {k: sorted(other for other in busy - {k} if conflict(k, other)) for k in tasks}
    done, blocked = set(), set()
    for name, role in roles.items():
        keys = role["required"]
        effects = {op: value for (task, op), value in operations.items() if task == name}
        unresolved = any(state in {"unknown", "partial"} for state in effects.values())
        if (s.nodes[name]["status"] in {"done", "accepted"} and keys and set(keys) <= valid
                and getattr(s, "original_roles", {}).get(name, role["role"]) == role["role"]
                and role["qualified"] is True
                and role["read_only"] is (role["role"] != "writer")
                and (role["role"] == "reviewer" or tasks[name].get("kind") != "review")
                and (role["role"] != "reviewer" or role["independent"] is True)
                and name not in busy and not unresolved
                and (name not in pending or effects[pending[name]] == "success")):
            done.add(name)
        if (not role["permission"] or not role["qualified"] or unresolved or keys is None
                or not set(keys) <= valid or name in occupied):
            blocked.add(name)
        if any(state == "success" and pending.get(name, op) == op for op, state in effects.items()):
            blocked.add(name)
        if name in claimed or holders[name]:
            blocked.add(name)
    for _ in tasks:
        done = {k for k in done if set(tasks[k]["dependencies"]) <= done}
    slots, budget = (v[0] - sum(v[1:]) for v in (s.frame["slots"], s.frame["budget"]))
    states, unmet = {}, {}
    selected, competing = [], {}
    for name in sorted(tasks):
        unmet[name] = sorted(set(tasks[name]["dependencies"]) - done)
        competing[name] = [prior for prior in selected if conflict(name, prior)]
        if s.nodes[name]["status"] in {"done", "accepted", "cancelled"}:
            states[name] = "closed"
        elif name in active:
            states[name] = "active"
        elif name in blocked or unmet[name]:
            states[name] = "blocked"
        elif not slots or not budget or competing[name]:
            states[name] = "defer"
        else:
            selected.append(name)
            states[name] = "selected"
            slots -= 1
            budget -= 1
    return states, unmet, slots, budget, holders, competing


class Recovery(unittest.TestCase):
    def compare_reference(self, result, expected):
        self.assertEqual(({k: v["state"] for k, v in result["tasks"].items()},
                          {k: v["unmet"] for k, v in result["tasks"].items()},
                          result["slots_left"], result["budget_left"],
                          {k: v["occupied"] for k, v in result["tasks"].items()},
                          {k: v["competing"] for k, v in result["tasks"].items()}), expected)

    def verify(self, s, expected, history=(), before=None):
        oracle = full_reference(s, history)
        result = run(s, history, before)
        self.assertEqual(result["selected"], expected)
        self.assertEqual(result, run(s, history, before))
        self.assertFalse(result["authorization_granted"] or result["parallel_safe"]
                         or result["runtime_verified"])
        self.compare_reference(result, oracle)
        if not history:
            full = s.run()
            for key in ("tasks", "selected", "slots_left", "budget_left"):
                self.assertEqual(result[key], full[key])
        return result["recovery"]

    def test_requirements(self):
        old = self.verify(scenario(), ["T0", "T1", "T2"])["checkpoint"]
        short = self.verify(scenario(2), ["T0", "T1"], before=old)
        self.assertEqual(short["removed"], ["T2"])
        self.assertEqual(self.verify(scenario(), ["T0", "T1", "T2"],
                                     before=short["checkpoint"])["recomputed"], ["T2"])
        s = scenario()
        s.roles["T2"]["permission"] = False
        local = self.verify(s, ["T0", "T1"], before=old)
        self.assertEqual(local["recomputed"], ["T2"])
        self.assertEqual(local["retained"], ["T0", "T1"])
        s = scenario()
        s.manifest["tasks"][2].update(dependencies=["T1"], initial_status="planned")
        self.verify(s, ["T0", "T1"], before=old)

    def writer(self):
        s = scenario()
        for key in ("T0", "T2"):
            s.roles[key].update(role="writer", read_only=False)
        s.frame["slots"][2] = 1
        return s

    def test_worker_and_transfer(self):
        for reason in ("lost", "timeout", "interrupted"):
            self.verify(self.writer(), ["T1"], events(reason))
        stages = ["lost", "stopped", "observed", "handoff"]
        for i in range(1, 4):
            self.verify(self.writer(), ["T1"], events(*stages[:i]))
        s = self.writer()
        s.frame["slots"][2] = 0
        self.verify(s, ["T0", "T1"], events(*stages))
        for suffix in (["lost"], ["observed"], ["handoff"]):
            with self.assertRaises(eg.Invalid):
                run(s, events(*(stages + suffix)))
        with self.assertRaises(eg.Invalid):
            run(s, events("timeout"))

    def test_drift(self):
        old = run(scenario())["recovery"]["checkpoint"]
        s = scenario()
        s.roles["T1"]["qualified"] = False
        self.verify(s, ["T0", "T2"], before=old)
        s = scenario()
        s.frame["policy"] = eg.digest("new")
        report = self.verify(s, ["T0", "T1", "T2"], before=old)
        self.assertEqual((report["mode"], report["reasons"]), ("full", ["policy"]))
        s = scenario()
        s.frame["slots"][0] = 1
        report = self.verify(s, ["T0"], before=old)
        self.assertEqual((report["mode"], report["reasons"]), ("full", ["slots"]))
        s.roles["T0"]["permission"] = False
        report = self.verify(s, ["T1"], before=report["checkpoint"])
        self.assertIn("T1", report["affected"])
        self.assertNotIn("T1", report["retained"])
        self.assertIn("T1", report["dependency_reused"])
        s.frame["expires"] = s.frame["observed"]
        with self.assertRaises(eg.Invalid):
            run(s, before=old)

    def test_reconfirm_closed_role(self):
        s = scenario()
        s.criterion("verified", "PASS")
        for i, status in enumerate(("done", "accepted")):
            name = f"T{i}"
            s.manifest["tasks"][i + 1].update(dependencies=[name], initial_status="planned")
            s.nodes[name].update(status=status, reasons=["state:" + status])
            s.roles[name].update(role="reviewer", required=["verified"])
        old = self.verify(s, ["T2"])["checkpoint"]
        for field in ("qualified", "independent", "read_only"):
            for value in (False, None):
                s.roles["T0"][field] = value
                result = run(s, before=old)
                self.compare_reference(result, full_reference(s, []))
                self.assertEqual(result["selected"], [])
                self.assertEqual(result["recovery"]["invalidated"]["T0"]["reasons"], [field])
                self.assertEqual(s.run()["selected"], ["T2"])
                s.roles["T0"][field] = True
                old = self.verify(s, ["T2"], before=result["recovery"]["checkpoint"])["checkpoint"]
        s.roles["T0"].update(available=False, permission=False)
        self.assertFalse(self.verify(s, ["T2"], before=old)["invalidated"])

    def test_original_role_at_handoff(self):
        s = scenario()
        s.manifest["tasks"][1].update(dependencies=["T0"], initial_status="planned")
        s.nodes["T0"].update(status="done", reasons=["state:done"])
        s.criterion("verified", "PASS")
        s.roles["T0"].update(role="writer", read_only=False, required=["verified"])
        s.original_roles = {"T0": "writer"}
        old = self.verify(s, ["T1", "T2"])["checkpoint"]
        s.roles["T0"].update(role="reader", read_only=True)
        for previous in (None, old):
            for _ in range(2):
                result = run(s, before=previous)
                self.compare_reference(result, full_reference(s, []))
                self.assertEqual(result["selected"], ["T2"])
                self.assertIn("original-role", result["tasks"]["T0"]["reasons"])
                self.assertEqual(result["recovery"]["invalidated"]["T0"]["reasons"], ["original-role"])
                previous = result["recovery"]["checkpoint"]
                self.assertEqual(previous["original_roles"], {"T0": "writer"})
        for invalid in ({}, None, {"T0": "reader"}, {"T0": "other"}, {"T0": "writer", "T2": "reader"}):
            s.original_roles = invalid
            with self.assertRaises(eg.Invalid):
                run(s, before=old)
        s.original_roles = {"T0": "writer"}
        s.roles["T0"].update(role="writer", read_only=False)
        self.verify(s, ["T1", "T2"], before=previous)
        with self.assertRaises(eg.Invalid):
            run(s, before=dict(old, version="loop-recovery/v1"))
        with self.assertRaises(eg.Invalid):
            run(s, before=dict(old, original_roles={}))

    def test_role_change_after_completed_transfer(self):
        s = scenario()
        s.manifest["tasks"][1].update(dependencies=["T0"], initial_status="planned")
        s.nodes["T0"].update(status="accepted", reasons=["state:accepted"])
        s.criterion("verified", "PASS")
        s.roles["T0"].update(role="writer", read_only=False, required=["verified"])
        s.original_roles = {"T0": "writer"}
        history = events("lost", "stopped", "observed", "handoff")
        old = self.verify(s, ["T1", "T2"], history)["checkpoint"]
        s.roles["T0"].update(role="reader", read_only=True)
        report = self.verify(s, ["T2"], history, old)
        self.assertEqual(report["invalidated"]["T0"]["reasons"], ["original-role"])
        self.assertEqual(report["workers"]["T0"], "handoff")
        with self.assertRaises(eg.Invalid):
            run(s, history[:-1])
        s.nodes["T0"]["owner"] = "A"
        s.frame["slots"][2] = 1
        with self.assertRaises(eg.Invalid):
            run(s, history)
        s.roles["T0"].update(role="writer", read_only=False)
        with self.assertRaises(eg.Invalid):
            run(s, history)

    def test_switch_pending_operation(self):
        s = scenario()
        history = events("attempt", "absent", "attempt", "absent")
        for event in history[2:]:
            event["data"].update(operation="O2", intent=eg.digest("second"))
        s.pending = {"T0": "O"}
        old = run(s, history)["recovery"]["checkpoint"]
        for pending in ({"T0": "O2"}, {}):
            s.pending = pending
            result = run(s, history, old)
            self.compare_reference(result, full_reference(s, history))
            self.assertEqual(result["tasks"]["T0"].get("pending_operation"), pending.get("T0"))
            self.assertEqual(result["recovery"]["affected"], ["T0"])
            self.assertEqual(result["recovery"]["retained"], ["T1", "T2"])
            old = result["recovery"]["checkpoint"]

    def test_effects(self):
        for state in ("unknown", "success", "partial", "absent"):
            history = events("attempt", state)
            expected = ["T0", "T1", "T2"] if state == "absent" else ["T1", "T2"]
            report = self.verify(scenario(), expected, history)
            self.assertEqual(report["operations"]["O"], state)
            self.assertEqual(report["readback"], ["O"] if state in ("unknown", "partial") else [])
        s = scenario()
        s.manifest["tasks"][1].update(dependencies=["T0"], initial_status="planned")
        s.nodes["T0"].update(status="done", reasons=["state:done"])
        s.criterion("verified", "PASS")
        s.roles["T0"]["required"] = ["verified"]
        self.verify(s, ["T1", "T2"])
        self.verify(s, ["T2"], events("attempt"))

        self.verify(s, ["T1", "T2"], events("attempt", "success"))
        partial = events("attempt", "partial")
        old = self.verify(s, ["T2"], partial)["checkpoint"]
        report = self.verify(s, ["T1", "T2"], events("attempt", "partial", "success"), before=old)
        self.assertEqual(report["completed"]["O"], ["A", "B"])
        with self.assertRaises(eg.Invalid):
            run(s, events("attempt", "partial", "absent"))
        graph = s.frame["evidence"]
        upstream = base.target(graph, "upstream", "test")
        upstream["binding"]["head"] = eg.digest(s.frame["head"])
        base.proof(graph, upstream, name="prior")
        graph["edges"].append(["verified", "depends_on", "upstream"])
        s.deadlines = {"upstream": "2026-12-20T00:00:01Z"}
        old = run(s)["recovery"]["checkpoint"]
        later = NOW + base.dt.timedelta(seconds=1)
        oracle = full_reference(s, [], later)
        result = run(s, before=old, now=later)
        self.compare_reference(result, oracle)
        self.assertEqual(result["selected"], ["T2"])
        self.assertEqual(result["tasks"], run(s, now=later)["tasks"])
        self.assertEqual(result["recovery"]["expired"], [eg.digest("upstream")])
        self.assertIn("EXPIRED", result["tasks"]["T0"]["criteria"]["verified"])
        self.assertEqual(result["recovery"]["recomputed"], ["T0", "T1"])

    def test_reintroduced_closed_task_after_writer_transfer(self):
        history = events("lost", "stopped", "observed", "handoff")
        for event in history:
            event["task"] = "T2"

        def completed(role):
            s = scenario()
            s.criterion("verified", "PASS")
            s.nodes["T2"].update(status="done", reasons=["state:done"])
            s.roles["T2"].update(role=role, read_only=role != "writer", required=["verified"])
            s.original_roles = {"T2": role}
            return s

        old = self.verify(completed("writer"), ["T0", "T1"], history)["checkpoint"]
        reader = completed("reader")
        with self.assertRaises(eg.Invalid):
            run(reader, history, old)
        removed = self.verify(scenario(2), ["T0", "T1"], history, old)
        self.assertEqual(removed["removed"], ["T2"])
        report = self.verify(reader, ["T0", "T1"], history, removed["checkpoint"])
        self.assertEqual(report["checkpoint"]["original_roles"], {"T2": "reader"})
        self.assertEqual(report["affected"], ["T2"])
        self.assertFalse(report["invalidated"])
        reader.roles["T2"]["qualified"] = False
        changed = self.verify(reader, ["T0", "T1"], history, report["checkpoint"])
        self.assertEqual(changed["invalidated"]["T2"]["reasons"], ["qualified"])

    def test_reintroduced_idle_task_after_writer_transfer(self):
        history = events("lost", "stopped", "observed", "handoff")
        for event in history:
            event["task"] = "T2"
        s = scenario()
        s.nodes["T2"].update(status="done", reasons=["state:done"])
        s.criterion("verified", "PASS")
        s.roles["T2"].update(role="writer", read_only=False, required=["verified"])
        old = self.verify(s, ["T0", "T1"], history)["checkpoint"]
        removed = self.verify(scenario(2), ["T0", "T1"], history, old)["checkpoint"]
        ready = self.verify(scenario(), ["T0", "T1", "T2"], history, removed)
        self.assertEqual(ready["workers"]["T2"], "handoff")
        self.assertEqual(ready["affected"], ["T2"])
        replayed = self.verify(scenario(), ["T0", "T1", "T2"], history, ready["checkpoint"])
        self.assertEqual(replayed["affected"], [])
        for outcome in ("unknown", "partial", "success", "absent"):
            attempts = events("lost", "stopped", "observed", "handoff", "attempt", outcome)
            for event in attempts:
                event["task"] = "T2"
            expected = ["T0", "T1", "T2"] if outcome == "absent" else ["T0", "T1"]
            result = self.verify(scenario(), expected, attempts, ready["checkpoint"])
            self.assertEqual(result["operations"]["O"], outcome)
        for state in ("planned", "blocked", "cancelled"):
            s = scenario()
            s.nodes["T2"].update(status=state, reasons=["state:" + state])
            self.assertEqual(run(s, history, removed)["selected"], ["T0", "T1"])
        for state in tc.ACTIVE:
            s = scenario()
            s.nodes["T2"]["status"] = state
            s.frame["slots"][2] = 1
            with self.assertRaises(eg.Invalid):
                run(s, history, removed)
        s = scenario()
        s.roles["T2"].update(role="writer", read_only=False)
        s.frame["slots"][2] = 1
        s.nodes["T2"].update(owner="C", reasons=["claimed"])
        with self.assertRaises(eg.Invalid):
            run(s, history, removed)
        s.nodes["T2"]["owner"] = "B"
        self.verify(s, ["T0", "T1"], history, removed)
        for occupied in (0, 1):
            reader = scenario()
            reader.frame["slots"][2] = occupied
            with self.assertRaises(eg.Invalid):
                run(reader, history[:-1])
        writer = scenario()
        writer.frame["slots"][2] = 1
        writer.roles["T2"].update(role="writer", read_only=False)
        held = run(writer, history[:-1])
        self.assertIn("await-handoff", held["tasks"]["T2"]["reasons"])

    def test_current_occupancy_after_handoff(self):
        history = events("lost", "stopped", "observed", "handoff")
        s = self.writer()
        s.nodes["T0"].update(owner="B", reasons=["claimed"])
        held = self.verify(s, ["T1"], history)["checkpoint"]
        for state in ("in_progress", "reviewing"):
            s.nodes["T0"].update(status=state, owner=None, reasons=["state:" + state])
            self.verify(s, ["T1"], history, held)
        s.nodes["T0"].update(status="ready", owner="B", reasons=["expired-claim"])
        s.roles["T0"]["locks"] = s.roles["T1"]["locks"] = ["database"]
        locked = self.verify(s, [], history, held)["checkpoint"]
        s.nodes["T0"].update(owner=None, reasons=[])
        s.frame["slots"][2] = 0
        released = self.verify(s, ["T0"], history, locked)
        self.assertEqual(released["affected"], ["T0", "T1", "T2"])
        self.assertEqual(run(s, history)["tasks"]["T1"]["competing"], ["T0"])

    def test_definition_change_without_selection_change(self):
        for key, value in (("dod", ["different"]), ("verification", ["new check"]), ("priority", 2)):
            with self.subTest(key=key):
                s = scenario(4)
                for i in (1, 2):
                    s.manifest["tasks"][i].update(dependencies=[f"T{i-1}"], initial_status="planned")
                old = self.verify(s, ["T0", "T3"])["checkpoint"]
                s.manifest["tasks"][0][key] = value
                s.frame["manifest"] = s.view["manifest_sha256"] = eg.digest(s.manifest)
                s.frame["ledger"] = s.view["ledger_sha256"] = eg.digest([s.doc, s.frame["manifest"]])
                report = self.verify(s, ["T0", "T3"], before=old)
                self.assertEqual(report["recomputed"], ["T0", "T1", "T2"])
                self.assertEqual(report["dependency_reused"], ["T3"])
                self.assertEqual(report["affected"], ["T0"])
                self.assertEqual(report["retained"], ["T1", "T2", "T3"])
                again = self.verify(s, ["T0", "T3"], before=report["checkpoint"])
                self.assertEqual(again["affected"], [])
                self.assertEqual(again["reasons"], ["unchanged"])

    def test_yaml_definition_uses_pinned_manifest_when_needed(self):
        s = scenario()
        s.manifest["tasks"][0]["date"] = base.dt.date(2026, 12, 20)
        s.manifest["tasks"][1]["metadata"] = {1: "one"}
        old = self.verify(s, ["T0", "T1", "T2"])["checkpoint"]
        s.frame["manifest"] = s.view["manifest_sha256"] = eg.digest("changed")
        report = self.verify(s, ["T0", "T1", "T2"], before=old)
        self.assertEqual(report["affected"], ["T0", "T1"])
        self.assertEqual(report["dependency_reused"], ["T2"])

    def test_removed_history(self):
        for steps in (("attempt", "success"), ("lost", "stopped", "observed", "handoff")):
            history = events(*steps)
            for event in history:
                event["task"] = "T2"
            s = scenario()
            s.roles["T2"].update(role="writer", read_only=False)
            old = run(s, history)["recovery"]["checkpoint"]
            report = self.verify(scenario(2), ["T0", "T1"], history, old)
            self.assertEqual(report["removed"], ["T2"])
            with self.assertRaises(eg.Invalid):
                run(scenario(2), history[:-1])

    def test_original_occupancy(self):
        s = self.writer()
        lost = events("lost")
        lost[0]["data"]["paths"] = ["file1"]
        self.verify(s, [], lost)
        for paths in ([], ["a b"]):
            lost[0]["data"]["paths"] = paths
            self.verify(s, [], lost)
        for paths in (["a b", 1], ["a b", "x" * 1025], [None]):
            lost[0]["data"]["paths"] = paths
            with self.assertRaises(eg.Invalid):
                run(s, lost)

    def test_independent_operations(self):
        history = events("attempt", "success", "attempt", "absent")
        for event in history[2:]:
            event["data"].update(operation="O2", intent=eg.digest("second"))
        s = scenario()
        self.verify(s, ["T1", "T2"], history)
        s.pending = {"T0": "O2"}
        self.verify(s, ["T0", "T1", "T2"], history)
        s.pending = {"T0": "O"}
        self.verify(s, ["T1", "T2"], history)
        # O2 cannot be presented as a retry before its first attempt.
        s.pending = {"T0": "O2"}
        with self.assertRaises(eg.Invalid):
            run(s, history[:2])
        s.pending = {}
        self.verify(s, ["T1", "T2"], history[:2])
        s.pending = {"T0": "missing"}
        with self.assertRaises(eg.Invalid):
            run(s, history)

    def test_pending_closed_and_lost_evidence(self):
        s = scenario()
        s.nodes["T0"].update(status="done", reasons=["state:done"])
        s.manifest["tasks"][1].update(dependencies=["T0"], initial_status="planned")
        s.criterion("verified", "PASS")
        s.roles["T0"]["required"] = ["verified"]
        s.pending = {"T0": "O"}
        first = events("attempt", "absent")
        old = self.verify(s, ["T2"], first)["checkpoint"]
        self.assertEqual(run(s, first)["tasks"]["T0"]["state"], "closed")
        history = events("attempt", "absent", "attempt", "success")
        old = self.verify(s, ["T1", "T2"], history, old)["checkpoint"]
        for missing in ([], None):
            s.roles["T0"]["required"] = missing
            report = self.verify(s, ["T2"], history, old)
            self.assertEqual(report["invalidated"]["T0"]["reasons"], ["missing-list"])

    def test_uncertain_after_partial(self):
        s = scenario()
        prefix = ("attempt", "partial", "unknown")
        report = self.verify(s, ["T1", "T2"], events(*prefix))
        self.assertEqual(report["completed"]["O"], ["A"])
        self.assertEqual(report["readback"], ["O"])
        self.verify(s, ["T1", "T2"], events(*prefix, "success"), report["checkpoint"])
        with self.assertRaises(eg.Invalid):
            run(s, events(*prefix, "absent"))

    def test_integrity(self):
        s = scenario()
        first = events("attempt")
        old = self.verify(s, ["T1", "T2"], first)["checkpoint"]
        self.assertEqual(run(s, first * 2), run(s, first))
        retry = events("attempt", "absent", "attempt")
        report = self.verify(s, ["T1", "T2"], retry + [retry[1]], old)
        self.assertEqual(report["operations"], {"O": "unknown"})
        with self.assertRaises(ValueError):
            full_reference(s, first + [dict(first[0], task="T1")])
        for invalid in (first + [dict(first[0], task="T1")], events("attempt", "attempt"),
                        events("attempt", "partial", "attempt"), events("lost", "handoff"),
                        events("attempt", "success")[::-1], [dict(first[0], sequence=True)]):
            with self.assertRaises(eg.Invalid):
                run(s, invalid)
        with self.assertRaises(eg.Invalid):
            run(s, first, tail=eg.digest([]))
        with self.assertRaises(eg.Invalid):
            run(s, before=old)
        self.verify(s, ["T1", "T2"], events("attempt", "absent", "attempt"), before=old)


class Command(unittest.TestCase):
    setUp = base.CoordinationContracts.setUp

    def test_bound_replay(self):
        self.check_packet(0, 0)

    def test_invalid_tail(self):
        self.check_packet(0, 2, invalid_tail=True)

    def test_recovery_packet_limits(self):
        root = self.root
        for size in (131072, 131073, 4 * 1024 * 1024, 4 * 1024 * 1024 + 1):
            with self.subTest(size=size):
                self.root = root / str(size)
                self.root.mkdir()
                self.check_packet(size, 2 if size > 4 * 1024 * 1024 else 0)

    def test_large_replayed_history(self):
        self.check_packet(0, 0, repeated=True)

    def test_strict_recovery_json(self):
        for raw in (b'{"events":[],"events":[]}', b'[NaN]', b'["\xff"]', b'[' * 65 + b']' * 65):
            with self.assertRaises(eg.Invalid):
                eg.decode_json(raw.ljust(131073))

    def check_packet(self, size, code, *, invalid_tail=False, repeated=False):
        doc = base.valid_v2()
        base.write_contract(self.root, doc)
        frame = base.CoordinationContracts.bound(self, doc)
        ledger = self.root / "ledger.yaml"
        ledger.write_text(loop_yaml.dump_yaml(doc))
        frame["ledger"] = hashlib.sha256(ledger.read_bytes()).hexdigest()
        args = ["recover", str(ledger), "--repo-root", str(self.root),
                "--protected-history-sha256", tc.loop_core.protected_history_digest(doc["events"]) or "none"]
        history = events("attempt", "absent") if repeated else []
        for label, data in (("snapshot", frame), ("recovery", dict(
                version=recovery.VERSION, snapshot=eg.digest(frame), before=None, events=history * 200, deadlines={}, pending={}, original_roles={}))):
            path = self.root / (label + ".json")
            raw = json.dumps(data).encode()
            if repeated and label == "recovery":
                self.assertGreater(len(raw), 131072)
            path.write_bytes(raw.ljust(size) if label == "recovery" else raw)
            args.extend(["--" + label, str(path), "--" + label + "-sha256",
                         hashlib.sha256(path.read_bytes()).hexdigest()])
        before = base.CoordinationContracts.tree(self)
        tail = eg.digest("missing" if invalid_tail else list(map(eg.digest, history)))
        out = io.StringIO()
        with patch.object(loopctl, "_trusted_current_time", return_value=NOW), \
                contextlib.redirect_stdout(out), patch("socket.socket.connect", side_effect=AssertionError):
            self.assertEqual(loopctl.main(args + ["--events-sha256", tail]), code, out.getvalue())
        self.assertEqual(before, base.CoordinationContracts.tree(self))
        if not code:
            self.assertEqual(json.loads(out.getvalue())["selected"], ["T1"])
