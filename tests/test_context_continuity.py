import copy
import importlib.util
import json
import pathlib
import subprocess
import tempfile
import unittest

import yaml


ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE = ROOT / "skills" / "loop-engineering" / "scripts" / "context_continuity.py"
SPEC = importlib.util.spec_from_file_location("context_continuity", MODULE)
continuity = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(continuity)


def metrics(tokens=1000, quality=90):
    return {
        "objective_total_tokens": tokens,
        "wall_time_seconds": 100,
        "repeated_reads": 1,
        "review_fix_rounds": 2,
        "stale_context_errors": 1,
        "blockers": 0,
        "handoff_bootstrap_tokens": 100,
        "quality_score": quality,
    }


def document():
    checkpoint = {
        "checkpoint_id": "cp-1",
        "objective_id": "issue-165",
        "repository_id": "github.com/jeffery777/codex-dev-skills",
        "branch": "codex/165-context-continuity-rollover",
        "head_sha": "a" * 40,
        "worktree_state": "clean",
        "completed": ["implementation"],
        "remaining": ["review"],
        "verification": ["tests passed"],
        "risks": [],
        "next_packet": "run independent review",
        "source_writer": "source",
        "destination_writer": "destination",
        "source_stop_writing_confirmed": True,
    }
    return {
        "contract_version": continuity.CONTRACT_VERSION,
        "assessment_id": "assessment-1",
        "objective_id": "issue-165",
        "repository_id": "github.com/jeffery777/codex-dev-skills",
        "review_fix": {"completed_rounds": 2, "assessment_trigger_rounds": 2},
        "signals": {
            "stale_findings": 1,
            "repeated_reads": 1,
            "phase_boundary": True,
            "compaction_or_token_pressure": False,
            "independent_high_noise_packet": False,
            "current_context_can_reground": True,
            "human_gate_required": False,
        },
        "runtime": {
            "surface": "cli",
            "control_surface": "cli-exec",
            "mode": "non-interactive",
        },
        "worktree": {"state": "clean"},
        "ownership": {
            "source_writer": "source",
            "exclusive_transfer_ready": True,
            "parallel_packet_disjoint": False,
        },
        "checkpoint": checkpoint,
        "lineage": {
            "rollover_id": "rollover-1",
            "prior_rollover_id": None,
            "prior_checkpoint_sha256": None,
            "progress_since_prior_rollover": True,
            "progress_evidence": ["implementation changed since prior checkpoint"],
            "seen_rollovers": [],
            "graph_projection": "absent",
        },
        "comparison": {
            "same_context": metrics(1200, 90),
            "fresh_rollover": metrics(1000, 92),
        },
    }


def boundary_document(kind="integrated", event="after-task"):
    value = document()
    value["review_fix"]["completed_rounds"] = 0
    value["signals"].update(
        stale_findings=0, repeated_reads=0, phase_boundary=False, compaction_or_token_pressure=True
    )
    value["task_boundary"] = {
        "event": event,
        "next_task": {
            "objective_id": value["objective_id"],
            "packet": value["checkpoint"]["next_packet"],
            "ready": True,
            "kind": kind,
            "context_demand": "large",
        },
    }
    if kind != "integrated":
        value["checkpoint"] = None
        value["ownership"].update(parallel_packet_disjoint=True, exclusive_transfer_ready=False)
    return value


def planned_boundary():
    value = boundary_document()
    ids = ["handoff", "scan", "index", "models", "routing", "end-to-end"]
    plan = value["project_plan"] = {
        "source": "approved-plan", "revision": "r3", "goal": "safe continuity",
        "objective_id": value["objective_id"], "repository_id": value["repository_id"],
        "coordinator": "source", "acceptance": "verify all six outcomes",
        "authority": "user brief r3, offline checks only", "decisions": ["keep order"],
        "pending": [], "reporting": "report each outcome and decision to user",
        "last_report": "scan passed", "next_reason": "validate sharing before comparison",
        "next_packet": "index: check reader handoff",
        "stages": [
            {"id": name, "work": "verify " + name, "acceptance": name + " checks pass",
             "owner": "team", "status": status, "evidence": [] if status == "pending" else [name + "@r3"]}
            for name, status in zip(ids, ["completed", "completed", "active"] + ["pending"] * 3)
        ],
    }
    value["checkpoint"].update(completed=ids[:2], remaining=ids[2:],
                               next_packet=plan["next_packet"],
                               project_plan_sha256=continuity.checkpoint_sha256(plan))
    value["task_boundary"]["next_task"]["packet"] = plan["next_packet"]
    return value


class ProjectPlanTests(unittest.TestCase):
    def test_receiver_restores_six_stages_after_index_packet(self):
        value = planned_boundary()
        original = copy.deepcopy(value["project_plan"])
        result = continuity.assess(json.loads(json.dumps(value)), expected_plan=original)
        self.assertEqual(result["execution_mode"], "fresh-orchestrator")
        self.assertEqual(result["project_plan"]["completed"], ["handoff", "scan"])
        self.assertEqual(result["project_plan"]["remaining"], ["index", "models", "routing", "end-to-end"])
        self.assertTrue(result["project_plan"]["source_compared"])
        self.assertFalse(result["automatic_rollover_authorized"])
        plan = value["project_plan"]
        value["checkpoint"] = None
        plan["stages"][2]["status"] = "completed"
        plan["next_packet"] = value["task_boundary"]["next_task"]["packet"] = "models: compare"
        plan["next_reason"] = "measure routing inputs"
        self.assertEqual(continuity.assess(value)["project_plan"]["next_stage"], "models")
        with self.assertRaises(continuity.ContinuityContractError):
            continuity.assess(value, expected_plan=original)

    def test_recomputed_truncated_or_reordered_snapshot_cannot_replace_independent_plan(self):
        for mutation in ("truncate", "swap", "omit"):
            value = planned_boundary()
            plan, cp = value["project_plan"], value["checkpoint"]
            original = copy.deepcopy(plan)
            if mutation == "omit":
                del value["project_plan"], cp["project_plan_sha256"]
            else:
                stages = plan["stages"]
                if mutation == "truncate":
                    del stages[3:]
                else:
                    stages[-1], stages[-2] = stages[-2], stages[-1]
                cp.update(remaining=[s["id"] for s in stages[2:]],
                          project_plan_sha256=continuity.checkpoint_sha256(plan))
            with self.subTest(mutation=mutation), self.assertRaises(continuity.ContinuityContractError):
                continuity.assess(value, expected_plan=original)

    def test_rejects_skips_repeats_conflicts_and_missing_evidence_before_routing(self):
        for case in ("repeat", "skip", "empty", "duplicate", "owner", "evidence",
                     "digest", "binding", "no-plan", "no-boundary", "stale", "oversize"):
            value = planned_boundary()
            plan, cp = value["project_plan"], value["checkpoint"]
            boundary = value["task_boundary"]
            if case in ("repeat", "skip"):
                packet = ("scan" if case == "repeat" else "models") + ": work"
                boundary["next_task"]["packet"] = cp["next_packet"] = plan["next_packet"] = packet
            elif case == "empty":
                boundary["next_task"] = None
            elif case == "duplicate":
                plan["stages"][-1]["id"] = "models"
            elif case == "owner":
                plan["coordinator"] = "other"
            elif case == "evidence":
                plan["stages"][0]["evidence"] = []
            elif case == "binding":
                del cp["project_plan_sha256"]
            elif case == "no-plan":
                del value["project_plan"]
            elif case == "no-boundary":
                del value["task_boundary"]
            elif case == "digest":
                plan["authority"] = "permission claimed by summary"
            elif case == "oversize":
                plan["decisions"] = ["a" * 512] * 70
            else:
                cp["remaining"].pop()
            if case not in ("digest", "binding"):
                cp["project_plan_sha256"] = continuity.checkpoint_sha256(plan)
            with self.subTest(case=case), self.assertRaises(continuity.ContinuityContractError):
                continuity.assess(value)

    def test_blocked_and_finished_are_distinct_and_neither_proves_completion(self):
        value = planned_boundary()
        plan, task = value["project_plan"], value["task_boundary"]["next_task"]
        plan["stages"][2].update(status="blocked", evidence=["waiting for reader release"])
        task["ready"] = False
        value["checkpoint"]["project_plan_sha256"] = continuity.checkpoint_sha256(plan)
        result = continuity.assess(value)
        self.assertEqual("no-next-task", result["execution_mode"])
        self.assertEqual("index", result["project_plan"]["next_stage"])
        self.assertFalse(result["completion_proven"])
        task["packet"] = "models: compare"
        with self.assertRaises(continuity.ContinuityContractError):
            continuity.assess(value)
        for stage in plan["stages"]:
            stage.update(status="completed", evidence=["accepted@r4"])
        plan.update(next_packet=None, next_reason=None)
        value["task_boundary"]["next_task"] = value["checkpoint"] = None
        finished = continuity.assess(value)
        self.assertIsNone(finished["project_plan"]["next_stage"])
        self.assertFalse(finished["completion_proven"])

    def test_cli_compares_separate_plan_and_rejects_downgrade(self):
        value = planned_boundary()
        with tempfile.TemporaryDirectory() as temp:
            source, path = pathlib.Path(temp) / "plan.yaml", pathlib.Path(temp) / "input.yaml"
            source.write_text(yaml.safe_dump(value["project_plan"]))
            command = [str(ROOT / "scripts/project-python"), str(MODULE.with_name("loopctl.py")),
                       "context-health", str(path), "--project-plan", str(source)]
            for current, expected in ((value, 0), (boundary_document(), 1)):
                path.write_text(yaml.safe_dump(current))
                result = subprocess.run(command, capture_output=True, text=True, cwd=ROOT)
                self.assertEqual(result.returncode, expected, result.stderr)
                output = json.loads(result.stdout)
                if not expected:
                    self.assertTrue(output["result"]["project_plan"]["source_compared"])
                else:
                    self.assertEqual(output["status"], "rejected")


class TaskBoundaryTests(unittest.TestCase):
    def assert_mode(self, value, mode, decision):
        result = continuity.assess(value)
        self.assertEqual(decision, result["decision"])
        self.assertEqual(mode, result["execution_mode"])
        for key in ("runtime_action_performed", "automatic_rollover_authorized", "task_created",
                    "completion_proven"):
            self.assertFalse(result[key])
        return result

    def test_ready_boundary_preempts_round_threshold_but_pressure_alone_does_not_select(self):
        for event in ("before-task", "after-task"):
            with self.subTest(event=event):
                value = boundary_document(event=event)
                result = self.assert_mode(value, "fresh-orchestrator", "prepare-fresh-rollover")
                self.assertTrue(result["assessment_trigger_reached"])
                value["task_boundary"]["next_task"]["context_demand"] = "small"
                self.assert_mode(value, "continue-current-session", "continue-current-context")
                value["task_boundary"]["next_task"]["context_demand"] = "large"
                for pressure in (None, False):
                    value["signals"]["compaction_or_token_pressure"] = pressure
                    result = self.assert_mode(value, "continue-current-session", "continue-current-context")
                    self.assertEqual(pressure is None, "context-pressure-unknown" in result["notices"])
                value["signals"]["repeated_reads"] = 1
                self.assert_mode(value, "fresh-orchestrator", "prepare-fresh-rollover")

    def test_explicit_missing_or_unready_next_task_suppresses_old_delegation(self):
        for missing in (True, False):
            value = boundary_document("independent")
            value["review_fix"]["completed_rounds"] = 3
            value["signals"]["independent_high_noise_packet"] = True
            if missing:
                value["task_boundary"]["next_task"] = None
            else:
                value["task_boundary"]["next_task"]["ready"] = False
            result = self.assert_mode(value, "no-next-task", "continue-current-context")
            self.assertFalse(result["assessment_trigger_reached"])
            value["signals"]["human_gate_required"] = True
            self.assert_mode(value, "stop-for-human-gate", "stop-for-human-gate")

    def test_mismatched_objective_and_checkpoint_packet_stop(self):
        for field in ("objective_id", "packet"):
            value = boundary_document()
            value["task_boundary"]["next_task"][field] = "unrelated"
            self.assert_mode(value, "stop-for-human-gate", "stop-for-human-gate")

    def test_independent_large_or_noisy_work_needs_disjoint_ownership(self):
        value = boundary_document("independent")
        self.assert_mode(value, "shared-subagent", "delegate-bounded-subagent")
        value["signals"]["compaction_or_token_pressure"] = None
        self.assert_mode(value, "continue-current-session", "continue-current-context")
        value["signals"]["independent_high_noise_packet"] = True
        self.assert_mode(value, "shared-subagent", "delegate-bounded-subagent")
        value["ownership"]["parallel_packet_disjoint"] = False
        self.assert_mode(value, "reground-current-session", "reground-current-context")

    def test_session_worker_retains_owner_and_never_falls_through_to_rollover(self):
        for surface, control in (("cli", "cli-exec"), ("desktop", "desktop-thread")):
            value = boundary_document("independent-session")
            value["runtime"].update(surface=surface, control_surface=control)
            value["signals"]["independent_high_noise_packet"] = True
            self.assert_mode(value, "independent-session-worker", "continue-current-context")
            for section, field, change in (
                ("runtime", "control_surface", "none"),
                ("runtime", "mode", "interactive"),
                ("ownership", "parallel_packet_disjoint", False),
                ("worktree", "state", "dirty"),
            ):
                with self.subTest(surface=surface, field=field):
                    unavailable = copy.deepcopy(value)
                    unavailable[section][field] = change
                    self.assert_mode(unavailable, "reground-current-session", "reground-current-context")
            value["checkpoint"] = document()["checkpoint"]
            value["ownership"]["exclusive_transfer_ready"] = True
            self.assert_mode(value, "reground-current-session", "reground-current-context")

    def test_early_rollover_still_requires_measurement_checkpoint_and_runtime(self):
        for section, field, change in (
            ("runtime", "control_surface", "none"),
            ("ownership", "exclusive_transfer_ready", False),
            ("checkpoint", "source_stop_writing_confirmed", False),
            ("comparison", "fresh_rollover", metrics(1400)),
            ("comparison", "fresh_rollover", metrics(None)),
        ):
            with self.subTest(field=field, change=change):
                value = boundary_document()
                value[section][field] = change
                self.assert_mode(value, "reground-current-session", "reground-current-context")
        value = boundary_document()
        value["checkpoint"] = None
        self.assert_mode(value, "reground-current-session", "reground-current-context")

    def test_new_owner_can_work_before_progress_but_cannot_roll_over_again(self):
        for kind, mode, decision in (
            ("integrated", "continue-current-session", "continue-current-context"),
            ("independent", "shared-subagent", "delegate-bounded-subagent"),
            ("independent-session", "independent-session-worker", "continue-current-context"),
        ):
            with self.subTest(kind=kind):
                value = boundary_document(kind, "before-task")
                value["lineage"].update(
                    prior_rollover_id="prior", prior_checkpoint_sha256="c" * 64,
                    progress_since_prior_rollover=False, progress_evidence=[],
                    seen_rollovers=[{"rollover_id": "prior", "checkpoint_sha256": "c" * 64}],
                )
                if kind == "integrated":
                    stopped = self.assert_mode(value, "stop-for-human-gate", "stop-for-human-gate")
                    self.assertIn("consecutive-rollover-without-material-progress", stopped["violations"])
                    value["checkpoint"] = None
                    value["ownership"]["exclusive_transfer_ready"] = False
                    value["task_boundary"]["next_task"]["context_demand"] = "small"
                self.assert_mode(value, mode, decision)

    def test_reclassifying_a_seen_handoff_cannot_delegate_again(self):
        value = boundary_document()
        value["lineage"]["seen_rollovers"] = [{
            "rollover_id": "rollover-1",
            "checkpoint_sha256": continuity.checkpoint_sha256(value["checkpoint"]),
        }]
        value["task_boundary"]["next_task"]["kind"] = "independent-session"
        value["ownership"]["parallel_packet_disjoint"] = True
        result = self.assert_mode(value, "no-op", "prepare-fresh-rollover")
        self.assertTrue(result["idempotent_replay"])
        value["checkpoint"] = None
        self.assert_mode(value, "stop-for-human-gate", "stop-for-human-gate")

    def test_optional_boundary_is_strict_and_preserves_legacy_shape(self):
        legacy = document()
        self.assertNotIn("execution_mode", continuity.assess(legacy))
        legacy["signals"]["compaction_or_token_pressure"] = None
        with self.assertRaises(continuity.ContinuityContractError):
            continuity.assess(legacy)
        for field, invalid in (
            ("packet", ""), ("ready", 1), ("kind", "fork"), ("context_demand", "unknown"),
            ("objective_id", None), ("authorized", True),
        ):
            value = boundary_document()
            value["task_boundary"]["next_task"][field] = invalid
            with self.subTest(field=field), self.assertRaises(continuity.ContinuityContractError):
                continuity.assess(value)
        for boundary in (None, {"event": "after-task"}, {"event": "bad", "next_task": None}):
            value = boundary_document()
            value["task_boundary"] = boundary
            with self.assertRaises(continuity.ContinuityContractError):
                continuity.assess(value)
        value = boundary_document()
        del value["signals"]["compaction_or_token_pressure"]
        with self.assertRaises(continuity.ContinuityContractError):
            continuity.assess(value)


class ContextContinuityTests(unittest.TestCase):
    def test_two_round_threshold_only_assesses_and_never_authorizes_action(self):
        value = document()
        value["signals"].update(stale_findings=0, repeated_reads=0, phase_boundary=False)
        result = continuity.assess(value)
        self.assertEqual("continue-current-context", result["decision"])
        self.assertTrue(result["assessment_trigger_reached"])
        self.assertFalse(result["automatic_rollover_authorized"])
        self.assertFalse(result["runtime_action_performed"])
        self.assertFalse(result["task_created"])

    def test_trigger_is_configurable(self):
        value = document()
        value["review_fix"] = {"completed_rounds": 2, "assessment_trigger_rounds": 3}
        result = continuity.assess(value)
        self.assertEqual("continue-current-context", result["decision"])
        self.assertFalse(result["assessment_trigger_reached"])

    def test_five_decisions_are_reachable(self):
        cases = []
        healthy = document()
        healthy["signals"].update(stale_findings=0, repeated_reads=0, phase_boundary=False)
        cases.append((healthy, "continue-current-context"))
        dirty = document()
        dirty["worktree"]["state"] = "dirty"
        dirty["checkpoint"]["worktree_state"] = "dirty"
        cases.append((dirty, "reground-current-context"))
        delegated = document()
        delegated["signals"]["independent_high_noise_packet"] = True
        delegated["ownership"]["parallel_packet_disjoint"] = True
        cases.append((delegated, "delegate-bounded-subagent"))
        cases.append((document(), "prepare-fresh-rollover"))
        blocked = document()
        blocked["signals"]["human_gate_required"] = True
        cases.append((blocked, "stop-for-human-gate"))
        for value, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(expected, continuity.assess(value)["decision"])

    def test_dirty_interactive_and_missing_control_surface_do_not_false_complete(self):
        variants = []
        dirty = document()
        dirty["worktree"]["state"] = "dirty"
        dirty["checkpoint"]["worktree_state"] = "dirty"
        variants.append(dirty)
        interactive = document()
        interactive["runtime"]["mode"] = "interactive"
        variants.append(interactive)
        ide = document()
        ide["runtime"] = {"surface": "ide", "control_surface": "none", "mode": "interactive"}
        variants.append(ide)
        for value in variants:
            result = continuity.assess(value)
            self.assertEqual("reground-current-context", result["decision"])
            self.assertFalse(result["runtime_action_performed"])
            self.assertFalse(result["task_created"])

    def test_checkpoint_requires_single_writer_and_source_stop(self):
        same_writer = document()
        same_writer["checkpoint"]["destination_writer"] = "source"
        with self.assertRaisesRegex(continuity.ContinuityContractError, "distinct"):
            continuity.assess(same_writer)
        not_stopped = document()
        not_stopped["checkpoint"]["source_stop_writing_confirmed"] = False
        result = continuity.assess(not_stopped)
        self.assertEqual("reground-current-context", result["decision"])
        self.assertIn("source-writer-has-not-stopped", result["notices"])

    def test_exact_rollover_replay_is_noop_and_conflict_is_rejected(self):
        value = document()
        digest = continuity.checkpoint_sha256(value["checkpoint"])
        value["lineage"]["seen_rollovers"] = [
            {"rollover_id": "rollover-1", "checkpoint_sha256": digest}
        ]
        replay = continuity.assess(value)
        self.assertTrue(replay["idempotent_replay"])
        self.assertFalse(replay["runtime_action_performed"])
        conflict = copy.deepcopy(value)
        conflict["lineage"]["seen_rollovers"][0]["checkpoint_sha256"] = "b" * 64
        result = continuity.assess(conflict)
        self.assertEqual("stop-for-human-gate", result["decision"])
        self.assertIn("rollover-id-reused-with-different-checkpoint", result["violations"])

    def test_anti_recursion_requires_material_progress(self):
        value = document()
        value["lineage"]["prior_rollover_id"] = "rollover-0"
        value["lineage"]["prior_checkpoint_sha256"] = "c" * 64
        value["lineage"]["progress_since_prior_rollover"] = False
        value["lineage"]["seen_rollovers"] = [
            {"rollover_id": "rollover-0", "checkpoint_sha256": "c" * 64}
        ]
        result = continuity.assess(value)
        self.assertEqual("stop-for-human-gate", result["decision"])
        self.assertIn("consecutive-rollover-without-material-progress", result["violations"])

    def test_graph_is_advisory_only(self):
        value = document()
        value["lineage"]["graph_projection"] = "advisory-conflicting"
        result = continuity.assess(value)
        self.assertEqual("prepare-fresh-rollover", result["decision"])
        self.assertEqual("advisory-only", result["graph_authority"])
        self.assertIn("graph-lineage-conflict-ignored-as-advisory", result["notices"])

    def test_comparison_counts_bootstrap_in_total_and_requires_quality(self):
        result = continuity.assess(document())
        self.assertTrue(result["comparison"]["qualified"])
        shifted = document()
        shifted["comparison"]["fresh_rollover"] = metrics(1400, 92)
        self.assertFalse(continuity.assess(shifted)["comparison"]["qualified"])
        lower_quality = document()
        lower_quality["comparison"]["fresh_rollover"] = metrics(900, 80)
        self.assertFalse(continuity.assess(lower_quality)["comparison"]["qualified"])

    def test_missing_comparison_measurements_regrounds(self):
        value = document()
        value["comparison"]["fresh_rollover"]["objective_total_tokens"] = None
        result = continuity.assess(value)
        self.assertEqual("reground-current-context", result["decision"])
        self.assertIn("measured-rollover-comparison-unavailable", result["notices"])

    def test_unknown_fields_and_boolean_integer_fail_closed(self):
        unknown = document()
        unknown["authority"] = True
        with self.assertRaisesRegex(continuity.ContinuityContractError, "unknown field"):
            continuity.assess(unknown)
        malformed = document()
        malformed["review_fix"]["completed_rounds"] = True
        with self.assertRaises(continuity.ContinuityContractError):
            continuity.assess(malformed)
        for malformed_enum in ([], {}, None):
            with self.subTest(malformed_enum=malformed_enum):
                value = document()
                value["runtime"]["surface"] = malformed_enum
                with self.assertRaises(continuity.ContinuityContractError):
                    continuity.assess(value)

    def test_prior_lineage_and_bootstrap_cost_fail_closed(self):
        missing_digest = document()
        missing_digest["lineage"]["prior_rollover_id"] = "rollover-0"
        with self.assertRaisesRegex(continuity.ContinuityContractError, "present together"):
            continuity.assess(missing_digest)
        shifted = document()
        shifted["comparison"]["fresh_rollover"]["handoff_bootstrap_tokens"] = 2000
        with self.assertRaisesRegex(continuity.ContinuityContractError, "cannot exceed"):
            continuity.assess(shifted)

    def test_prior_lineage_requires_durable_matching_progress_evidence(self):
        value = document()
        value["lineage"].update(
            prior_rollover_id="rollover-0",
            prior_checkpoint_sha256="c" * 64,
            seen_rollovers=[
                {"rollover_id": "rollover-0", "checkpoint_sha256": "c" * 64}
            ],
        )
        self.assertEqual("prepare-fresh-rollover", continuity.assess(value)["decision"])
        mismatch = copy.deepcopy(value)
        mismatch["lineage"]["prior_checkpoint_sha256"] = "d" * 64
        with self.assertRaisesRegex(continuity.ContinuityContractError, "must match"):
            continuity.assess(mismatch)
        no_evidence = document()
        no_evidence["lineage"]["progress_evidence"] = []
        with self.assertRaisesRegex(continuity.ContinuityContractError, "must not be empty"):
            continuity.assess(no_evidence)

    def test_same_checkpoint_under_new_rollover_id_stops(self):
        value = document()
        digest = continuity.checkpoint_sha256(value["checkpoint"])
        value["lineage"]["seen_rollovers"] = [
            {"rollover_id": "rollover-0", "checkpoint_sha256": digest}
        ]
        result = continuity.assess(value)
        self.assertEqual("stop-for-human-gate", result["decision"])
        self.assertIn("checkpoint-reused-under-new-rollover-id", result["violations"])

    def test_loopctl_context_health_is_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "assessment.yaml"
            path.write_text(yaml.safe_dump(document(), sort_keys=False), encoding="utf-8")
            result = subprocess.run(
                [
                    str(ROOT / "scripts" / "project-python"),
                    str(ROOT / "skills" / "loop-engineering" / "scripts" / "loopctl.py"),
                    "context-health",
                    str(path),
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(0, result.returncode, result.stderr)
            output = json.loads(result.stdout)
            self.assertEqual("assessed", output["status"])
            self.assertFalse(output["result"]["runtime_action_performed"])
            self.assertFalse(output["result"]["task_created"])


if __name__ == "__main__":
    unittest.main()
