---
name: project-orchestrator
description: Coordinate a bounded project or review/fix closure when the next phase must be selected. Clear single-task requests use the matching focused skill directly.
---

# project-orchestrator

Runtime compatibility: shared

工程階段與完成標準共用 `../../policies/engineering-workflow-contract.md`；
filesystem 安裝改讀 `${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/engineering-workflow-contract.md`。
Runtime 操作依當次 adapter 與能力證據選取，既有 Codex qualification 仍適用。

執行方式選用：先讀 `../../policies/reusable-workflow-contract.md` 的
`Contract-Preserving Capability Selection`；本地安裝改讀
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/reusable-workflow-contract.md`。
可重用契約相容的原生／內建／本地執行結果；本技能的必要步驟、證據與輸出仍適用。
同一契約的 Contextual Prompt Composition 與 Decision And Stop Conditions
規範當次派工、驗證尺度、已授權續行及真正停止條件。

GitHub control plane: when the target repository is hosted on GitHub and the
workflow reads or mutates GitHub state, follow
`../../policies/github-control-plane-policy.md` relative to this skill in
source or plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/github-control-plane-policy.md`
after filesystem installation.

Code Mode tool orchestration: before batching, concurrent calls, or substantial
tool-driven orchestration, read
`../../policies/code-mode-tool-orchestration-policy.md` relative to this skill in source or plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/code-mode-tool-orchestration-policy.md`
after filesystem installation.

Context continuity: for user decisions and task-end reports, at multi-task boundaries,
when unfinished review/fix rounds reach the configured
threshold, context drift appears, or fresh rollover is assessed, read
`../../policies/context-continuity-policy.md` relative to this skill in source
or plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/context-continuity-policy.md`
after filesystem installation.

Exact-head content review: when routing an existing change request toward
merge readiness,
follow `../../policies/exact-head-merge-review-contract.md` relative to this
skill in source or plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/exact-head-merge-review-contract.md`
after filesystem installation.

審查程式碼或合併差異時，先依 `../../policies/reusable-workflow-contract.md` 的
`Project Review Checks` 選擇唯讀工具並核對證據。filesystem 安裝改讀
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/reusable-workflow-contract.md` 的同名小節。

## Purpose

Use this skill when Codex needs to decide how to advance a bounded project or task: handle it as a single implementation slice, plan first, delegate or hand off, run review, prepare continuation, or stop for a human gate.

This skill is the shared orchestration layer for Codex CLI and Codex Desktop.
It may use bounded shared subagents when the runtime supports them and ownership
is disjoint. Desktop user-owned task/thread/worktree actions remain a separate
runtime adapter. When a capability is unavailable, use the current session,
prompts, task briefs, continuation prompts, or a sequential execution path.

## Routing Rules

Before delegating, choose the child model and effort for the actual workload.
Apply “Native subagent effort and Persistent mode” in
`../../policies/model-selection-policy.md` (filesystem installs use
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/model-selection-policy.md`).
For competing designs with interacting constraints, consider a qualified
GPT-6.3 Astra xHigh role directly when deeper comparison justifies its cost.
Use a bounded experiment budget and observable stop conditions for Persistent.

- At task start and scope/design changes, assess impact and unknowns under the
  engineering policy's Risk, Review Timing And Evidence Lifecycle. Unknown is
  not low. Route high-risk design to independent deep design/security analysis
  early, then deep code review and necessary proportional scan as substantial
  code/diff exists; final-candidate acceptance is not the starting gate.
- Select retest/review/rescan by affected boundaries; record rationale/coverage
  for unaffected evidence reuse. Final Merge Review checks sufficient current
  evidence and complete new-head range, not automatic whole-repository deep scans.
- For continuation/closeout, keep the compact evidence index, original-failure
  replacement coverage and protected unresolved/intermittent/shared/referenced
  records; context slimming or absent retention never authorizes deletion.

- If the task is already a single clear implementation slice, use `implementation-slice` semantics and do not over-plan.
- If the user delegates a larger bounded delivery objective, select `project-delivery` as the outer workflow.
- Select `loop-engineering` only when the user explicitly selects that workflow,
  the current request continues an identified active loop, or applicable repo
  policy requires it for this objective. A historical or unrelated loop spec,
  ledger, or decision contract is not a trigger. Ordinary delivery and candidate
  delegation do not require that entrypoint.
- If already operating inside `project-delivery`, select the next phase or slice instead of routing back to `project-delivery`.
- If source-of-truth or task order is unclear, use `planning`, `closure-triage`, or `task-continuation`.
- Route routine code/mixed review to `code-review` and prose quality to
  `docs-review`; high-risk work, including security-affecting Markdown policies,
  requires `code-review-deep` and applicable security analysis/scan. File type or
  docs-dominant classification cannot bypass the risk-first route.
- If a formal blocking decision is required for commit readiness, PR readiness, merge readiness, or repo policy, route through `code-review-gate` or `docs-review-gate`.
- If review findings need closure, route fixes through the smallest primitive workflow: `implementation-slice` for code or mixed changes, `docs-update` for docs-only changes, then rerun the relevant review primitive or formal gate for the current stage.
- If a change request exists, never route pre-commit review evidence directly
  to merge readiness. Require deterministic verification, complete exact-head
  content Merge Review, code/documentation coherence, and the formal gate. A
  changed head invalidates the content verdict. Evaluate provider enforcement
  separately; require GitHub receipts, Checks, Apps, Actions, or rulesets only
  when repository policy selects the GitHub enforcement profile.
- When a fix closes findings, rerun the appropriate review over the smallest
  justified affected scope. Assess Security Diff Scan applicability under the
  exact-head contract, recording scope and rationale when not applicable;
  widen when shared assumptions changed.
  Continue automatically after clean internal stages when the next action is
  read-only or already authorized.
- Two unfinished review/fix rounds trigger the default context-health
  reassessment, not an automatic stop or task creation/fork/rollover. A user or
  repo policy may set a different threshold or an explicit hard maximum; honor
  that maximum and report unresolved work when reached.
- Apply the context-continuity policy before choosing among current-context continuation, regrounding, bounded subagent delegation, fresh rollover preparation, or a human gate. Token/compaction pressure is advisory only.
- If the next unit should move to another session or worker, prepare a bounded continuation prompt or task brief.
- Stop when a human gate is required.

Thread adapter 選取前必須依 `../../docs/native-runtime-capabilities.md` 的
Thread Capability Discovery 核對當次完整 namespace/schema 與 deferred discovery；
filesystem 安裝使用 `${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/docs/native-runtime-capabilities.md`。
Desktop 本機、Desktop 遠端與 CLI/TUI 是不同入口；initial-missing 不等於
unavailable，清單不可觀察時保留 unknown。Skill reference 的 progressive
disclosure 不取代 runtime 工具搜尋。不得只靠 basename 或 OS 選 adapter。

## Delegation Economy

Before selecting a custom-agent candidate, the parent performs the shared
automatic qualification procedure in
`../loop-engineering/references/agent-qualification.md` (the same sibling path
in source, plugin, and filesystem installation). That reference owns the
complete procedure. Do not ask the user to supply qualification JSON or repeat
CLI arguments; a missing or inapplicable record retains baseline routing.

Delegate by disjoint ownership and useful parallelism, not by one worker per
discipline. Keep implementation, focused tests, and directly related docs with
one owner unless they form independently verifiable artifacts; keep author and
reviewer separate, and add an independent security reviewer only when the risk
or selected workflow requires it.

After dispatching a bounded independent set, continue parent-owned work and
then use one supported wait-for-any or mailbox wait for the active set. Do not
poll unchanged status. Workers report only decision-blocking questions and one
final structured receipt. Integrate completed results while other workers run,
and reuse the original worker for bounded follow-up when its ownership and
source revision remain valid.

## Checkout Selection

Choose local or worktree from the user's and repository's preferences, current
changes, writer ownership, required base, and actual isolation needs. A Git
repository or a new conversation alone does not require a worktree. Reuse a
suitable existing checkout when one writer can safely continue there. Separate
isolation may be needed for conflicting changes, concurrent writers, or a
different base that cannot safely coexist in the current checkout.

Explain a departure from the user's preferred placement before acting; do not
invent an approval step when the exact action is already authorized and the
active runtime permits it. Reuse an eligible worktree before creating another.
Placement selection does not authorize a new conversation, an external write,
or a destructive operation. A runtime-specific requirement for explicit intent
still applies to that operation; it is not a universal worktree policy. If the
selected action cannot meet that contract, continue in local only when safe or
prepare the bounded handoff without dispatching it.

The CLI non-interactive executor's private clone is a separate execution
isolation boundary, not a new worktree preference for the user's checkout.
Keep its clean-source, exact-head and integration checks unchanged.

## Workflow

1. Discover source-of-truth files and current state. On continuation, revalidate
   repository/worktree identity, branch/HEAD, tracked/untracked content, scope,
   ownership, phase, policy, environment, and evidence dependencies. Reuse reads
   and reviews only while those bindings match; re-read affected sources after
   drift and reground fully when provenance or freshness is uncertain.
   For multi-stage work, persist the full ordered plan at intake and update it
   after each decision and task. Follow Ordered project handoffs in the context
   policy. Reconcile all stages before resuming, transferring or closing.
2. Classify the request as a single task, bounded delivery objective, review, follow-up, continuation, or safety-blocked/ambiguous work.
3. Select the smallest safe next action and the appropriate skill or workflow.
4. Choose execution mode: current session, shared subagents, sequential fallback, Desktop control-plane handoff, or stop for human decision.
5. Apply Recipient verification in the context policy before dispatch and
   acceptance. Bind model and reasoning effort evidence to the actual recipient.
   Reuse existing authority only for the same action, target, scope and effect.
   Integrate or inspect results before advancing.
6. Run relevant verification and the review primitive or formal gate that matches the current stage.
7. Prepare continuation or readiness evidence when useful.
8. Before each task and after accepting it, assess the next ready task within
   the authorized objective. Check public context signals, drift, demand and
   whether work can be isolated. Use `task_boundary` in `context-health`
   without waiting for review rounds. Apply the shared policy's
   `execution_mode`. Keep integration for a session worker. For a successor,
   require read-only verification and acceptance before it coordinates.
   With no remaining work, finish without dispatch. Also reassess at the
   configured unfinished review/fix threshold. Execute no runtime rollover action without a
   complete checkpoint, exclusive sequential ownership transfer, source
   stop-writing, safe runtime capability, idempotency/lineage checks, and the
   separate authorization required for that exact action.

## Output

Apply **Orchestrator reporting** in the context-continuity policy. Report to
the user at a decision or task end. Explain the recommended choice or next
step and why. For a verified final objective, state completion without
inventing another task. Workers return evidence to the Orchestrator.

- Request classification
- Selected next action and reason, if unfinished
- Execution mode, if applicable
- Skill or workflow routed to
- Verification and review or gate result
- Handoff or continuation prompt, if useful
- Human gate, if any
