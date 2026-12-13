"""Strict context-health and fresh-rollover assessment contract."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any


CONTRACT_VERSION = "loop-context-continuity/v1"
DECISIONS = {
    "continue-current-context",
    "reground-current-context",
    "delegate-bounded-subagent",
    "prepare-fresh-rollover",
    "stop-for-human-gate",
}
SURFACES = {"desktop", "cli", "ide"}
CONTROL_SURFACES = {"desktop-thread", "cli-exec", "none"}
MODES = {"interactive", "non-interactive"}
WORKTREE_STATES = {"clean", "dirty"}
GRAPH_STATES = {"absent", "advisory-consistent", "advisory-conflicting"}
HEX_SHA256 = re.compile(r"^[0-9a-f]{64}$")
HEX_HEAD = re.compile(r"^[0-9a-f]{40}$")


class ContinuityContractError(ValueError):
    """Raised when continuity input is malformed or unsafe."""


def _object(value: Any, label: str, fields: set[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ContinuityContractError(f"{label} must be an object")
    unknown = set(value) - fields
    if unknown:
        raise ContinuityContractError(
            f"{label} contains unknown field(s): {', '.join(sorted(map(str, unknown)))}"
        )
    return value


def _string(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.encode("utf-8")) > 512:
        raise ContinuityContractError(f"{label} must be a bounded non-empty string")
    return value


def _boolean(value: Any, label: str) -> bool:
    if not isinstance(value, bool):
        raise ContinuityContractError(f"{label} must be boolean")
    return value


def _integer(value: Any, label: str, minimum: int = 0, maximum: int = 1_000_000) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise ContinuityContractError(
            f"{label} must be an integer from {minimum} to {maximum}"
        )
    return value


def _enum(value: Any, label: str, allowed: set[str]) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise ContinuityContractError(
            f"{label} must be one of: {', '.join(sorted(allowed))}"
        )
    return value


def _optional_digest(value: Any, label: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or HEX_SHA256.fullmatch(value) is None:
        raise ContinuityContractError(f"{label} must be null or a lowercase SHA-256")
    return value


def _bounded_strings(value: Any, label: str, *, required: bool = False) -> list[str]:
    if not isinstance(value, list) or len(value) > 128:
        raise ContinuityContractError(f"{label} must be a list with at most 128 items")
    result = [_string(item, f"{label} item") for item in value]
    if required and not result:
        raise ContinuityContractError(f"{label} must not be empty")
    return result


def canonical_checkpoint(checkpoint: dict[str, Any]) -> bytes:
    return json.dumps(
        checkpoint, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def checkpoint_sha256(checkpoint: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_checkpoint(checkpoint)).hexdigest()


def _validate_checkpoint(value: Any, objective_id: str) -> tuple[dict[str, Any] | None, bool]:
    if value is None:
        return None, False
    checkpoint = _object(
        value,
        "checkpoint",
        {
            "checkpoint_id",
            "project_plan_sha256",
            "objective_id",
            "repository_id",
            "branch",
            "head_sha",
            "worktree_state",
            "completed",
            "remaining",
            "verification",
            "risks",
            "next_packet",
            "source_writer",
            "destination_writer",
            "source_stop_writing_confirmed",
        },
    )
    _string(checkpoint.get("checkpoint_id"), "checkpoint.checkpoint_id")
    if _string(checkpoint.get("objective_id"), "checkpoint.objective_id") != objective_id:
        raise ContinuityContractError("checkpoint objective_id must match the assessment")
    _string(checkpoint.get("repository_id"), "checkpoint.repository_id")
    _string(checkpoint.get("branch"), "checkpoint.branch")
    head = checkpoint.get("head_sha")
    if not isinstance(head, str) or HEX_HEAD.fullmatch(head) is None:
        raise ContinuityContractError("checkpoint.head_sha must be a lowercase 40-hex Git SHA")
    _enum(
        checkpoint.get("worktree_state"),
        "checkpoint.worktree_state",
        WORKTREE_STATES,
    )
    _bounded_strings(checkpoint.get("completed"), "checkpoint.completed")
    _bounded_strings(checkpoint.get("remaining"), "checkpoint.remaining", required=True)
    _bounded_strings(checkpoint.get("verification"), "checkpoint.verification", required=True)
    _bounded_strings(checkpoint.get("risks"), "checkpoint.risks")
    _string(checkpoint.get("next_packet"), "checkpoint.next_packet")
    source = _string(checkpoint.get("source_writer"), "checkpoint.source_writer")
    destination = _string(
        checkpoint.get("destination_writer"), "checkpoint.destination_writer"
    )
    if source == destination:
        raise ContinuityContractError("checkpoint writers must be distinct")
    stopped = _boolean(
        checkpoint.get("source_stop_writing_confirmed"),
        "checkpoint.source_stop_writing_confirmed",
    )
    return checkpoint, stopped


METRIC_FIELDS = {
    "objective_total_tokens",
    "wall_time_seconds",
    "repeated_reads",
    "review_fix_rounds",
    "stale_context_errors",
    "blockers",
    "handoff_bootstrap_tokens",
    "quality_score",
}


def _metrics(value: Any, label: str) -> dict[str, int | None]:
    item = _object(value, label, METRIC_FIELDS)
    result: dict[str, int | None] = {}
    for field in METRIC_FIELDS:
        raw = item.get(field)
        if raw is None and field in {"objective_total_tokens", "wall_time_seconds", "quality_score"}:
            result[field] = None
        else:
            result[field] = _integer(raw, f"{label}.{field}")
    return result


def _comparison(value: Any) -> tuple[dict[str, Any], bool]:
    comparison = _object(value, "comparison", {"same_context", "fresh_rollover"})
    same = _metrics(comparison.get("same_context"), "comparison.same_context")
    fresh = _metrics(comparison.get("fresh_rollover"), "comparison.fresh_rollover")
    for label, item in (("same_context", same), ("fresh_rollover", fresh)):
        total = item["objective_total_tokens"]
        if total is not None and item["handoff_bootstrap_tokens"] > total:
            raise ContinuityContractError(
                f"comparison.{label}.handoff_bootstrap_tokens cannot exceed objective_total_tokens"
            )
    measured = all(
        item[field] is not None
        for item in (same, fresh)
        for field in ("objective_total_tokens", "wall_time_seconds", "quality_score")
    )
    qualified = bool(
        measured
        and fresh["objective_total_tokens"] <= same["objective_total_tokens"]
        and fresh["quality_score"] >= same["quality_score"]
        and fresh["stale_context_errors"] <= same["stale_context_errors"]
        and fresh["blockers"] <= same["blockers"]
    )
    return {"same_context": same, "fresh_rollover": fresh, "measured": measured}, qualified


def _next_task(value: Any) -> dict[str, Any] | None:
    boundary = _object(value, "task_boundary", {"event", "next_task"})
    _enum(boundary.get("event"), "task_boundary.event", {"before-task", "after-task"})
    if "next_task" not in boundary:
        raise ContinuityContractError("task_boundary.next_task must be an object or explicit null")
    if boundary["next_task"] is None:
        return None
    task = _object(
        boundary["next_task"],
        "task_boundary.next_task",
        {"objective_id", "packet", "ready", "kind", "context_demand"},
    )
    _string(task.get("objective_id"), "next_task.objective_id")
    _string(task.get("packet"), "next_task.packet")
    _boolean(task.get("ready"), "next_task.ready")
    _enum(task.get("kind"), "next_task.kind", {"integrated", "independent", "independent-session"})
    _enum(task.get("context_demand"), "next_task.context_demand", {"small", "large"})
    return task


def _project_plan(
    root: dict[str, Any], checkpoint: dict[str, Any] | None, task: dict[str, Any] | None,
    expected_plan: dict[str, Any] | None,
) -> dict[str, Any] | None:
    """Reconcile the ordered snapshot before routing, including blocked boundaries."""
    bound = checkpoint is not None and "project_plan_sha256" in checkpoint
    if "project_plan" not in root and not bound and expected_plan is None:
        return None
    if "task_boundary" not in root:
        raise ContinuityContractError("project_plan requires a task boundary")
    plan = _object(root.get("project_plan"), "project_plan", {
        "source", "revision", "coordinator", "repository_id", "objective_id", "goal", "acceptance", "stages",
        "decisions", "authority", "pending", "reporting", "last_report", "next_reason", "next_packet",
    })
    for key in ("source", "revision", "goal", "acceptance", "authority", "reporting", "last_report"):
        _string(plan.get(key), f"project_plan.{key}")
    for key in ("repository_id", "objective_id"):
        if plan.get(key) != root[key]:
            raise ContinuityContractError(f"project_plan.{key} mismatch")
    if plan.get("coordinator") != root["ownership"]["source_writer"]:
        raise ContinuityContractError("project plan coordinator mismatch")
    for key in ("decisions", "pending"):
        _bounded_strings(plan.get(key), f"project_plan.{key}")
    stages = plan.get("stages")
    if not isinstance(stages, list) or not 1 <= len(stages) <= 128:
        raise ContinuityContractError("project_plan requires 1 to 128 ordered stages")
    completed, remaining = [], []
    first = None
    for raw in stages:
        stage = _object(raw, "stage", {"id", "work", "acceptance", "owner", "status", "evidence"})
        name = _string(stage.get("id"), "stage.id")
        if ":" in name or name.strip() != name or name in completed or name in remaining:
            raise ContinuityContractError("stage IDs must be unique and trimmed")
        for key in ("work", "acceptance", "owner"):
            _string(stage.get(key), f"stage.{key}")
        state = _enum(stage.get("status"), "stage.status", {"completed", "active", "pending", "blocked"})
        _bounded_strings(stage.get("evidence"), "stage.evidence", required=state != "pending")
        if first is not None and state != "pending":
            raise ContinuityContractError("later stages must remain pending")
        if state == "completed":
            completed.append(name)
        else:
            remaining.append(name)
            if first is None:
                first = stage
    if first is None:
        if (task or checkpoint or plan["pending"]
                or any(k not in plan or plan[k] is not None for k in ("next_packet", "next_reason"))):
            raise ContinuityContractError("finished plan conflicts with outstanding work")
    else:
        _string(plan.get("next_reason"), "project_plan.next_reason")
        packet = _string(plan.get("next_packet"), "project_plan.next_packet")
        if not packet.startswith(first["id"] + ": ") or not packet.split(": ", 1)[1].strip():
            raise ContinuityContractError("next packet must identify the first unfinished stage")
        if not task or task["objective_id"] != root["objective_id"] or task["packet"] != packet:
            raise ContinuityContractError("next task must match the project plan")
        if task["ready"] != (first["status"] != "blocked"):
            raise ContinuityContractError("next task readiness conflicts with stage status")
    if len(canonical_checkpoint(plan)) > 32 * 1024:
        raise ContinuityContractError("project plan exceeds 32 KiB")
    digest = checkpoint_sha256(plan)
    if expected_plan is not None and plan != expected_plan:
        raise ContinuityContractError("project plan differs from independent source")
    if checkpoint is not None and (
        checkpoint.get("project_plan_sha256") != digest or checkpoint["completed"] != completed
        or checkpoint["remaining"] != remaining or checkpoint["next_packet"] != plan["next_packet"]
    ):
        raise ContinuityContractError("checkpoint does not bind the ordered project plan")
    return {"sha256": digest, "completed": completed, "remaining": remaining,
            "next_stage": first["id"] if first else None, "source_compared": expected_plan is not None}


def assess(
    document: dict[str, Any], *, expected_plan: dict[str, Any] | None = None,
) -> dict[str, Any]:
    root = _object(
        document,
        "document",
        {
            "contract_version",
            "assessment_id",
            "objective_id",
            "repository_id",
            "review_fix",
            "task_boundary",
            "project_plan",
            "signals",
            "runtime",
            "worktree",
            "ownership",
            "checkpoint",
            "lineage",
            "comparison",
        },
    )
    if root.get("contract_version") != CONTRACT_VERSION:
        raise ContinuityContractError(f"contract_version must be {CONTRACT_VERSION}")
    assessment_id = _string(root.get("assessment_id"), "assessment_id")
    objective_id = _string(root.get("objective_id"), "objective_id")
    repository_id = _string(root.get("repository_id"), "repository_id")

    review_fix = _object(
        root.get("review_fix"), "review_fix", {"completed_rounds", "assessment_trigger_rounds"}
    )
    rounds = _integer(review_fix.get("completed_rounds"), "review_fix.completed_rounds", 0, 100)
    trigger = _integer(
        review_fix.get("assessment_trigger_rounds"),
        "review_fix.assessment_trigger_rounds",
        1,
        100,
    )
    at_boundary = "task_boundary" in root
    task = _next_task(root["task_boundary"]) if at_boundary else None
    different_objective = task is not None and task["objective_id"] != objective_id
    ready = task is not None and task["ready"] and not different_objective
    trigger_reached = ready if at_boundary else rounds >= trigger

    signals = _object(
        root.get("signals"),
        "signals",
        {
            "stale_findings",
            "repeated_reads",
            "phase_boundary",
            "compaction_or_token_pressure",
            "independent_high_noise_packet",
            "current_context_can_reground",
            "human_gate_required",
        },
    )
    stale = _integer(signals.get("stale_findings"), "signals.stale_findings")
    repeated = _integer(signals.get("repeated_reads"), "signals.repeated_reads")
    phase_boundary = _boolean(signals.get("phase_boundary"), "signals.phase_boundary")
    token_pressure = signals.get("compaction_or_token_pressure")
    if token_pressure is not None or not (at_boundary and "compaction_or_token_pressure" in signals):
        _boolean(token_pressure, "signals.compaction_or_token_pressure")
    high_noise = _boolean(
        signals.get("independent_high_noise_packet"),
        "signals.independent_high_noise_packet",
    )
    can_reground = _boolean(
        signals.get("current_context_can_reground"),
        "signals.current_context_can_reground",
    )
    human_gate = _boolean(
        signals.get("human_gate_required"), "signals.human_gate_required"
    )

    runtime = _object(root.get("runtime"), "runtime", {"surface", "control_surface", "mode"})
    surface = _enum(runtime.get("surface"), "runtime.surface", SURFACES)
    control = _enum(runtime.get("control_surface"), "runtime.control_surface", CONTROL_SURFACES)
    mode = _enum(runtime.get("mode"), "runtime.mode", MODES)
    if surface == "desktop" and control not in {"desktop-thread", "none"}:
        raise ContinuityContractError("Desktop may use only desktop-thread or none")
    if surface == "cli" and control not in {"cli-exec", "none"}:
        raise ContinuityContractError("CLI may use only cli-exec or none")
    if surface == "ide" and control != "none":
        raise ContinuityContractError("IDE has no qualified independent task control surface")

    worktree = _object(root.get("worktree"), "worktree", {"state"})
    worktree_state = _enum(worktree.get("state"), "worktree.state", WORKTREE_STATES)
    ownership = _object(
        root.get("ownership"),
        "ownership",
        {"source_writer", "exclusive_transfer_ready", "parallel_packet_disjoint"},
    )
    source_writer = _string(ownership.get("source_writer"), "ownership.source_writer")
    exclusive = _boolean(
        ownership.get("exclusive_transfer_ready"), "ownership.exclusive_transfer_ready"
    )
    disjoint = _boolean(
        ownership.get("parallel_packet_disjoint"), "ownership.parallel_packet_disjoint"
    )

    checkpoint, source_stopped = _validate_checkpoint(root.get("checkpoint"), objective_id)
    digest = checkpoint_sha256(checkpoint) if checkpoint is not None else None
    if checkpoint is not None:
        if checkpoint["repository_id"] != repository_id:
            raise ContinuityContractError("checkpoint repository_id must match the assessment")
        if checkpoint["source_writer"] != source_writer:
            raise ContinuityContractError("checkpoint source_writer must match ownership")
        if checkpoint["worktree_state"] != worktree_state:
            raise ContinuityContractError(
                "checkpoint worktree_state must match the assessment"
            )

    plan = _project_plan(root, checkpoint, task, expected_plan)

    lineage = _object(
        root.get("lineage"),
        "lineage",
        {
            "rollover_id",
            "prior_rollover_id",
            "prior_checkpoint_sha256",
            "progress_since_prior_rollover",
            "progress_evidence",
            "seen_rollovers",
            "graph_projection",
        },
    )
    rollover_id = _string(lineage.get("rollover_id"), "lineage.rollover_id")
    prior_rollover = lineage.get("prior_rollover_id")
    if prior_rollover is not None:
        prior_rollover = _string(prior_rollover, "lineage.prior_rollover_id")
    prior_checkpoint = _optional_digest(
        lineage.get("prior_checkpoint_sha256"), "lineage.prior_checkpoint_sha256"
    )
    if (prior_rollover is None) != (prior_checkpoint is None):
        raise ContinuityContractError(
            "prior_rollover_id and prior_checkpoint_sha256 must be present together"
        )
    if prior_rollover == rollover_id:
        raise ContinuityContractError("rollover_id must differ from prior_rollover_id")
    progress = _boolean(
        lineage.get("progress_since_prior_rollover"),
        "lineage.progress_since_prior_rollover",
    )
    progress_evidence = _bounded_strings(
        lineage.get("progress_evidence"), "lineage.progress_evidence"
    )
    if progress and not progress_evidence:
        raise ContinuityContractError(
            "lineage.progress_evidence must not be empty when progress is true"
        )
    graph = _enum(lineage.get("graph_projection"), "lineage.graph_projection", GRAPH_STATES)
    seen = lineage.get("seen_rollovers")
    if not isinstance(seen, list) or len(seen) > 128:
        raise ContinuityContractError("lineage.seen_rollovers must be a bounded list")
    seen_map: dict[str, str] = {}
    for index, raw in enumerate(seen):
        item = _object(raw, f"lineage.seen_rollovers[{index}]", {"rollover_id", "checkpoint_sha256"})
        seen_id = _string(item.get("rollover_id"), "seen rollover_id")
        seen_digest = _optional_digest(item.get("checkpoint_sha256"), "seen checkpoint_sha256")
        if seen_digest is None:
            raise ContinuityContractError("seen checkpoint_sha256 must not be null")
        if seen_id in seen_map and seen_map[seen_id] != seen_digest:
            raise ContinuityContractError("seen rollover_id has conflicting checkpoint digests")
        seen_map[seen_id] = seen_digest

    if prior_rollover is not None:
        recorded_prior_digest = seen_map.get(prior_rollover)
        if recorded_prior_digest is None:
            raise ContinuityContractError(
                "prior_rollover_id must have durable evidence in seen_rollovers"
            )
        if recorded_prior_digest != prior_checkpoint:
            raise ContinuityContractError(
                "prior_checkpoint_sha256 must match seen_rollovers evidence"
            )
        if digest == prior_checkpoint:
            raise ContinuityContractError(
                "current checkpoint must differ from the prior rollover checkpoint"
            )

    comparison, comparison_qualified = _comparison(root.get("comparison"))
    kind = task["kind"] if task else None
    pressure_and_demand = (
        token_pressure is True and task is not None and task["context_demand"] == "large"
    )
    degraded = stale > 0 or repeated > 0 or phase_boundary or pressure_and_demand
    session_available = control != "none" and mode == "non-interactive" and worktree_state == "clean"
    prior_digest = seen_map.get(rollover_id)
    notices: list[str] = []
    violations: list[str] = []
    decision = "continue-current-context"
    fallback = "none"
    idempotent_replay = False
    execution_mode = None

    if graph == "advisory-conflicting":
        notices.append("graph-lineage-conflict-ignored-as-advisory")
    if token_pressure:
        notices.append("token-or-compaction-signal-is-advisory-only")
    elif token_pressure is None:
        notices.append("context-pressure-unknown")

    if human_gate:
        decision = "stop-for-human-gate"
        violations.append("human-gate-required")
    elif different_objective:
        decision = "stop-for-human-gate"
        violations.append("next-task-outside-current-objective")
    elif at_boundary and not ready:
        execution_mode = "no-next-task"
        notices.append("no-ready-next-task")
    elif task and checkpoint and task["packet"] != checkpoint["next_packet"]:
        decision = "stop-for-human-gate"
        violations.append("next-task-checkpoint-mismatch")
    elif not trigger_reached:
        notices.append("assessment-trigger-not-reached")
    # Legacy assessments only consult lineage on the rollover path. At a
    # boundary, reclassifying a replay must not create a new delegation.
    elif not at_boundary and high_noise and disjoint:
        decision = "delegate-bounded-subagent"
    elif not at_boundary and not degraded:
        notices.append("assessment-trigger-does-not-imply-rollover")
    elif prior_digest is not None:
        if prior_digest == digest:
            decision = "prepare-fresh-rollover"
            idempotent_replay = True
            execution_mode = "no-op"
            notices.append("rollover-idempotent-replay-no-runtime-mutation")
        else:
            decision = "stop-for-human-gate"
            violations.append("rollover-id-reused-with-different-checkpoint")
    elif digest in seen_map.values():
        decision = "stop-for-human-gate"
        violations.append("checkpoint-reused-under-new-rollover-id")
    elif kind == "independent-session":
        if disjoint and session_available and not source_stopped:
            execution_mode = "independent-session-worker"
            notices.append("session-worker-retains-current-orchestrator")
        else:
            decision = "reground-current-context"
            fallback = "current-session-or-paste-ready-prompt"
            notices.append("independent-session-worker-unavailable")
    elif kind == "independent" and (not disjoint or source_stopped):
        decision = "reground-current-context"
        fallback = "current-session-or-paste-ready-prompt"
        notices.append("parallel-ownership-unavailable")
    elif kind == "independent" and (high_noise or pressure_and_demand):
        decision = "delegate-bounded-subagent"
    elif not degraded:
        notices.append("assessment-trigger-does-not-imply-rollover")
    # A new owner must be able to do its first packet. Only another
    # transfer needs progress since the last accepted checkpoint.
    elif prior_rollover is not None and not progress and (not at_boundary or checkpoint is not None):
        decision = "stop-for-human-gate"
        violations.append("consecutive-rollover-without-material-progress")
    else:
        automatic_path = (
            checkpoint is not None
            and source_stopped
            and exclusive
            and progress
            and session_available
        )
        if not comparison["measured"]:
            decision = "reground-current-context"
            fallback = "current-session-or-paste-ready-prompt"
            notices.append("measured-rollover-comparison-unavailable")
        elif not comparison_qualified:
            decision = "reground-current-context"
            fallback = "current-session-or-paste-ready-prompt"
            notices.append("measured-rollover-cost-or-quality-regressed")
        elif automatic_path:
            decision = "prepare-fresh-rollover"
        else:
            decision = "reground-current-context"
            if checkpoint is None:
                notices.append("durable-checkpoint-incomplete")
            if not source_stopped:
                notices.append("source-writer-has-not-stopped")
            if not exclusive:
                notices.append("exclusive-transfer-not-ready")
            if worktree_state == "dirty":
                notices.append("dirty-worktree-requires-manual-or-current-context-fallback")
            if mode == "interactive":
                notices.append("interactive-mode-requires-manual-handoff")
            if control == "none":
                notices.append("runtime-control-surface-unavailable")
            fallback = "current-session-or-paste-ready-prompt"
            if not can_reground:
                notices.append("reground-capability-unconfirmed")

    result = {
        "contract_version": CONTRACT_VERSION,
        "assessment_id": assessment_id,
        "objective_id": objective_id,
        "decision": decision,
        "assessment_trigger_reached": trigger_reached,
        "assessment_trigger_rounds": trigger,
        "automatic_rollover_authorized": False,
        "runtime_action_performed": False,
        "task_created": False,
        "completion_proven": False,
        "source_of_authority": "repository-git-verification-review-and-accepted-platform-state",
        "checkpoint_sha256": digest,
        "idempotent_replay": idempotent_replay,
        "graph_authority": "advisory-only",
        "comparison": {**comparison, "qualified": comparison_qualified},
        "fallback": fallback,
        "notices": notices,
        "violations": violations,
        "valid_decisions": sorted(DECISIONS),
    }
    if plan is not None:
        result["project_plan"] = plan
    if at_boundary:
        result["execution_mode"] = execution_mode or {
            "continue-current-context": "continue-current-session",
            "reground-current-context": "reground-current-session",
            "delegate-bounded-subagent": "shared-subagent",
            "prepare-fresh-rollover": "fresh-orchestrator",
            "stop-for-human-gate": "stop-for-human-gate",
        }[decision]
    return result
