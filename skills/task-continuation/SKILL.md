---
name: task-continuation
description: Continue saved development work by reading current project state and selecting the next safe task or handoff. Use for continuation requests; preserve scope, ownership, and human gates.
---

# task-continuation

Runtime compatibility: shared

工程階段與完成標準共用 `../../policies/engineering-workflow-contract.md`；
filesystem 安裝改讀 `${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/engineering-workflow-contract.md`。
Runtime 操作依當次 adapter 與能力證據選取，既有 Codex qualification 仍適用。

當次交接遵循 `../../policies/reusable-workflow-contract.md` 的 Contextual
Prompt Composition 與 Decision And Stop Conditions；filesystem 安裝改讀
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/reusable-workflow-contract.md`。

Code Mode tool orchestration: follow
`../../policies/code-mode-tool-orchestration-policy.md` relative to this skill in source or plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/code-mode-tool-orchestration-policy.md`
after filesystem installation.

Context continuity: follow
`../../policies/context-continuity-policy.md` relative to this skill in source
or plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/context-continuity-policy.md`
after filesystem installation.

## Purpose

Use this skill when a larger bounded project is underway and Codex needs to continue safely by choosing the next task, preparing a continuation prompt or task brief for another session, worker, or sequential execution path, and preserving enough verified handoff context without treating chat memory as source of truth.

This shared skill prepares continuation artifacts and may route disjoint bounded
packets to shared subagents when supported. It does not guarantee opening a new
user-owned Codex task or conversation; that is a runtime control-plane action.

Context continuity follows the shared policy above.
Parallel subagent delegation, history-preserving fork, and fresh rollover are
distinct operations and must never be substituted silently.

## Workflow

1. Re-bootstrap from durable repository files: repo instructions, project specs, plans, task manifests, status docs, review evidence, policies, templates, and git state.
2. Identify canonical task states. Represent safety concerns as `blocked` with a
   safety blocker kind; use `unknown` only as a discovery classification before
   materializing canonical state.
3. Compare chat or handoff summaries against repository files. Treat summaries
   as context only. Under the engineering policy's evidence lifecycle, load the
   compact cause/fix/version/replacement index and current evidence first; preserve
   original-failure coverage and unresolved/intermittent/shared/referenced records.
   Missing originals leave claims unverified. Context slimming is not deletion;
   absent retention policy/period means retain and mark pending.
   For multi-stage work, recover the entire plan and compare its revision,
   ordered stages, evidence and next packet with independent sources under
   Ordered project handoffs. Stop dependent work on a missing or partial plan.
4. Select the smallest ready task that advances the bounded objective without expanding scope.
5. Before dispatch and after task acceptance, reassess the next authorized
   packet using the shared context policy. Check `task_boundary` and map
   `execution_mode` to a supported route. A session worker reports to the
   original coordinator. A fresh successor verifies the checkpoint against
   live sources and records acceptance before taking sole ownership. Stop
   dispatch when no ready packet remains. Choose the recommended execution mode:
   - `continue-current-session`
   - `new-session-prompt`
   - `shared-subagent`
   - `cli-session-handoff`
   - `desktop-task-handoff`
   - `fresh-rollover-prompt`
   - `stop-for-human-gate`
6. Prepare a continuation prompt or task brief when continuation is safe. Include
   the receiving role, exact ownership, current authority references, routine
   decisions allowed, required verification and escalation conditions. Reuse
   existing route/profile evidence when applicable; a summary creates no authority.
7. Route `cli-session-handoff` only when the user explicitly authorized one
   bounded CLI session mutation and the active CLI adapter can validate the
   exact executable, worktree, Git head, sandbox, and session identifier.
8. Require the next session or worker to re-read source-of-truth files before editing.
9. Stop for a human decision when continuation would cross a gate.
10. For a fresh rollover, include a digest-bound checkpoint with objective,
    completed/remaining work, exact Git state, verification, risk, next packet,
    writers, source stop-writing, lineage, and idempotency. If those facts or a
    safe runtime control surface are unavailable, select current-session
    regrounding or a paste-ready prompt and do not report rollover success.

## Stop Conditions

停止仍依賴未解決目標、產品、ownership、授權或範圍決策的操作；先釐清無法
解決的來源衝突、新出現或未解決的實質風險，以及高風險驗證不足。領域名稱
本身不阻擋已指派的唯讀審查或安全準備。既有有效授權不因階段切換失效；
缺少授權則交回具體決策。保留破壞性 safeguards、runtime 操作 gate 與
獨占 ownership 轉移要求，不把準備交接等同已派送或完成。

## Output

Apply **Orchestrator reporting** in the context-continuity policy. Report to
the user at a decision or task end. Explain the recommended choice or next
step and why. For a verified final objective, state completion without
inventing another task. Workers return evidence to the Orchestrator.

- Current state facts
- Inferences and uncertainty
- Candidate tasks by status
- Recommended next task and reason, if unfinished
- Recommended execution mode, if work remains
- Continuation prompt or task brief, if safe
- Current task summary, if useful
- Required source-of-truth files for the next agent to read
- Verification, review primitive, and formal gate requirements for the current stage
- Human gate, if any

## Templates

Use these templates when a target repository needs durable continuation artifacts:

- `../../templates/orchestration/task-manifest.template.yaml` or `${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/task-manifest.template.yaml`
- `../../templates/orchestration/task-continuation-report.template.md` or `${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/task-continuation-report.template.md`
- `../../templates/orchestration/next-session-prompt.template.md` or `${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/next-session-prompt.template.md`
- `../../templates/orchestration/current-task-summary.template.md` or `${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/current-task-summary.template.md`
