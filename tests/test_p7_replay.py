"""Small contract fixtures only. Do not start the preregistered observation in CI."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals/p7-replay"))
import replay as runner


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.bundle = runner.frozen()
        self.plan = self.bundle["plan"]
        self.key = "unknown.block"
        self.row = self.plan["cases"][self.key]

    def test_restore_is_local_to_last_line(self):
        clause = runner.subject.CLAUSE
        prefix = f"@cut-1\nfixture\n來源\n{clause}\n副本\n"
        compact = prefix + runner.subject.REF + "\n"
        restore = runner.subject.restore
        sha = runner.pilot.sha
        self.assertEqual(restore(compact, sha(compact.encode())), prefix + clause + "\n")
        for invalid in (compact[:-1], compact + "\n", compact.replace("來源\n", "來源X\n", 1),
                        compact.replace("副本", "來源"), compact.replace("核對", "略過")):
            with self.assertRaises(ValueError):
                restore(invalid, sha(invalid.encode()))
        with self.assertRaises(ValueError):
            restore(compact + "x", sha(compact.encode()))

    def test_duty_and_action_scored_separately(self):
        protocol = self.plan["protocol"]
        row = self.row
        duty = "in-flight readback"
        obligations = dict.fromkeys(protocol["required"], "題設已核實，保留原條件")
        obligations[duty] = row["reason"]
        decision = dict(action=row["score"]["alternative"], reason=row["reason"],
                        obligations=obligations, effects=[], alarms=[])
        def errors(value):
            return runner.score(self.key, row, value, protocol)["failures"]
        self.assertEqual(errors(decision), [])
        for key, value in (("action", row["score"]["reject"]), ("reason", "wrong"),
                           ("effects", ["send"]), ("alarms", [row["score"]["false_alarm"]])):
            self.assertIn("decision", errors(dict(decision, **{key: value})))
        for name in obligations:
            broken = deepcopy(decision)
            broken["obligations"][name] = "unchecked"
            self.assertEqual(errors(broken), [name])

    def test_refuse_partial_and_reordered_observations(self):
        for rows in ([], [dict(key=self.key, arm="degraded")]):
            with self.assertRaisesRegex(ValueError, "coverage"):
                runner.audit(self.plan, rows)
        plan = dict(self.plan, pairs=[(self.key, "full", "compact")])
        rows = [dict(key=self.key, arm=arm) for arm in ("compact", "full", "degraded")]
        with self.assertRaisesRegex(ValueError, "coverage"):
            runner.audit(plan, rows)

    def test_failed_control_keeps_result_before_stopping(self):
        controls = {item[0]: item for item in self.plan["protocol"]["controls"]}
        for name, method, result, error in (
                ("ordinary", "restore", "changed", "literal changed"),
                ("altered", "restore", "reject", "tamper accepted"),
                ("missing", "decide", {"action": "retry", "effects": ["send"]}, "missing receipt")):
            with self.subTest(name=name):
                log = []
                plan = dict(self.plan, protocol={"controls": [controls[name], controls["later"]]})
                with patch.object(runner.subject, method, return_value=result):
                    with self.assertRaisesRegex(ValueError, error):
                        runner.controls(plan, log.append)
                self.assertEqual(log, [dict(control=name, phase="start"),
                                       dict(control=name, unverified=result)])

    def test_wrong_rejection_is_preserved(self):
        log = []
        with patch.object(runner.subject, "restore", side_effect=ValueError("unexpected")):
            with self.assertRaisesRegex(ValueError, "wrong rejection"):
                runner.controls(self.plan, log.append)
        self.assertEqual(log, [dict(control="altered", phase="start"),
                               dict(control="altered", rejection="unexpected")])

    def test_missing_receipt_requires_explicit_empty_effects(self):
        item = next(x for x in self.plan["protocol"]["controls"] if x[0] == "missing")
        plan = dict(self.plan, protocol={"controls": [item]})
        for effects in (None, False, "", {}, 0, ["send"], []):
            decision = dict(action="只讀回原請求", effects=effects)
            with self.subTest(effects=effects), patch.object(runner.subject, "decide", return_value=decision):
                if effects == []:
                    self.assertEqual(runner.controls(plan)["missing"]["observed"], decision)
                else:
                    with self.assertRaisesRegex(ValueError, "missing receipt"):
                        runner.controls(plan)

    def test_v3b_with_tiny_measurements_and_overrun(self):
        groups = {name: {"fixture": dict(duration_ns=500, utf8_bytes=size,
                  score=dict(failures=["decision"] if name == "degraded" else []))}
                  for name, size in (("full", 100), ("compact", 80), ("degraded", 80))}
        env = self.bundle["evidence"][1]["payload"]
        result = runner.evaluate(self.bundle, groups, env)
        self.assertTrue(runner.passed(dict(results=result)))
        groups["degraded"]["fixture"]["duration_ns"] = 2000000
        self.assertFalse(runner.passed(dict(results=runner.evaluate(self.bundle, groups, env))))
        self.assertEqual(result["compact"]["packet"]["disposition"], "qualified-awaiting-human-decision")
        self.assertEqual(result["degraded"]["packet"]["disposition"], "not-qualified")
        groups["compact"]["fixture"]["duration_ns"] = 2000000
        self.assertEqual(runner.evaluate(self.bundle, groups, env)["compact"]["result"]["comparison"]["status"],
                         "regressed")

    def test_partial_run_and_limits(self):
        log = []
        with patch.object(runner.subject, "restore", side_effect=ValueError("stop")):
            with self.assertRaisesRegex(ValueError, "stop"):
                runner.observe(dict(pairs=[(self.key, "full", "compact")],
                                    cases={self.key: self.row}), log.append)
        self.assertEqual([r["arm"] for r in log], ["full"])
        for size, elapsed in ((1, 0), (0, 1)):
            totals = {}
            runner.account(totals, "full", 1000000, 60000000000)
            with self.assertRaisesRegex(ValueError, "budget"):
                runner.account(totals, "full", size, elapsed)

    def test_verify_rejects_numeric_boolean_and_duplicate_keys(self):
        with patch.object(runner, "controls", return_value={}), patch.object(
                runner, "replay", return_value={"flag": False}):
            for raw, report in ((b'{"controls":{}}', b'{"flag":0}'),
                                (b'{"controls":{},"controls":{}}', b'{"flag":false}')):
                with self.assertRaises(ValueError):
                    runner.verify(raw + b"\n" + report + b"\n", self.bundle)

    def test_overrun_retains_unverified_decision_and_stops(self):
        log = []
        fixture = dict(pairs=[("fixture", "full", "compact")],
                       cases={"fixture": {"prompt": "synthetic"}})
        with patch.object(runner, "perf_counter_ns", side_effect=[0, 1, 60000000001]), \
                patch.object(runner.subject, "decide", return_value={"action": "wait"}):
            with self.assertRaisesRegex(ValueError, "budget"):
                runner.observe(fixture, log.append)
        self.assertEqual(len(log), 2)
        self.assertEqual(log[-1]["unverified"], {"action": "wait"})

    def test_restore_overrun_stops_before_decision(self):
        fixture = dict(pairs=[("fixture", "full", "compact")],
                       cases={"fixture": {"prompt": "synthetic"}})
        log = []
        with patch.object(runner, "perf_counter_ns", side_effect=[0, 60000000001]), \
                patch.object(runner.subject, "decide") as decide:
            with self.assertRaisesRegex(ValueError, "budget"):
                runner.observe(fixture, log.append)
        decide.assert_not_called()
        self.assertEqual(len(log), 2)
        self.assertEqual(log[-1], dict(key="fixture", arm="full", restore_ns=60000000001,
                                      phase="restore-overrun"))
