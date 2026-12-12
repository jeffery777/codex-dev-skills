---
name: project-delivery
description: Complete a bounded multi-step development objective through implementation, verification, review, and handoff. Use for end-to-end delivery; one clear code change uses implementation-slice.
---

# project-delivery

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

Release state: for release preparation or release-sensitive review, follow
`../../policies/release-state-contract.md` relative to this skill in source or
plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/release-state-contract.md`
after filesystem installation.

Exact-head content review: after change-request creation, follow
`../../policies/exact-head-merge-review-contract.md` relative to this skill in
source or plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/exact-head-merge-review-contract.md`
after filesystem installation.

## Purpose

Use this skill when the user delegates an end-to-end project goal and expects the agent to act as delivery owner until the next real human gate.

For a single clear implementation task, prefer `implementation-slice`. Use `project-delivery` when the objective is larger than one slice but still bounded.

This is the ordinary bounded-delivery path. Load `loop-engineering` only when
the user requests that durable loop workflow or the repository already requires
its loop spec, ledger, or production decision contract. Autonomous continuation
and candidate delegation alone do not require a ledger or `decide` invocation.

## Workflow

1. Bootstrap from repo instructions, current git state, plans, specs, docs, status files, and review artifacts.
   On later slices, revalidate repository/worktree identity, branch/HEAD,
   tracked/untracked content, scope/ownership, phase, policy and environment.
   Reuse inspected sources only while those bindings hold; re-read affected
   sources on drift and reground fully if freshness or provenance is uncertain.
   For release-sensitive work, classify source/package version, candidate
   preparation, publication truth, active guidance, and historical records
   before proposing a mutation or readiness result.
   Assess actual risk now and after scope/design changes; unknown is not low.
   Apply Risk, Review Timing And Evidence Lifecycle in the engineering policy
   above. For high risk, obtain independent deep design/security analysis before
   substantial implementation; schedule early deep code review and necessary
   proportional scanning as code/diff becomes available, not only at step 6.
2. Apply `project-orchestrator` routing rules to classify the objective, select the next phase, and decide whether to proceed, hand off, or stop.
3. Produce or update a plan when the source of truth is incomplete.
4. Implement in small slices using `implementation-slice` semantics. When
   delegation helps, split by disjoint ownership and parallelism rather than
   discipline; keep code, focused tests, and directly related docs with the
   implementation owner by default.
   Before candidate delegation, the parent executes the shared automatic
   qualification procedure in `../loop-engineering/references/agent-qualification.md`
   (the same sibling path in source, plugin, and filesystem installation).
   That reference owns the complete procedure; qualification discovery and
   runtime-input preparation are parent work, not instructions the user must
   repeat. Preserve baseline fallback when evidence is absent.
5. Run relevant verification and inspect the diff.
6. Route routine code/mixed changes through `code-review` and prose quality through
   `docs-review`. High-risk changes, including security-affecting Markdown workflow
   instructions, require `code-review-deep` and applicable security analysis/scan
   under the engineering policy; a docs-only classification cannot bypass them.
   This step consolidates coverage begun early; it is not the first review trigger.
7. Use `code-review-gate` or `docs-review-gate` only when commit readiness, PR readiness, merge readiness, or repo policy requires a formal blocking decision.
8. If reviews or gates produce actionable blockers, close them through the
   smallest primitive workflow and rerun the affected review. Honor any explicit
   user or repo hard round limit and report unresolved work when reached.
   Reuse unchanged review evidence only when content, worktree, scope,
   assumptions, phase, policy and environment remain applicable; an unchanged
   commit alone does not establish freshness.
   After the default two unfinished review/fix rounds (or another configured
   threshold), apply the shared context-continuity policy. The threshold starts
   assessment only; it cannot auto-create or auto-roll over a task.
9. Sync docs or status files when that is part of the repo policy. During work
   and closeout, retain a compact cause/fix/version/replacement evidence index;
   replacement must cover the original failure and affected boundaries. Protect
   unresolved/intermittent/shared/referenced records; absent retention means retain.
   After changes, retest/review/rescan by impact and document valid evidence reuse;
   final candidate binding does not require blindly repeating every earlier check.
10. Prepare change-request readiness evidence and continue already-authorized
    actions. Before commit, push, pull/merge request creation, publication,
    merge, deploy, platform comments/reviews, or destructive actions, satisfy
    the applicable gate and exact-action authority; honor existing authorization
    instead of requesting it again merely because a phase ended.
11. After an authorized change-request creation or head update, treat
    pre-commit verdicts as implementation evidence only. Advance through exact-
    head deterministic verification, complete content Merge Review,
    code/documentation coherence, and the formal gate. Report optional provider
    enforcement separately. When repository policy selects the GitHub profile,
    also require its authorized receipt publication/readback and dedicated-App
    check without weakening its trust boundary. Relevant drift returns only the
    affected content or provider dimension to its earliest review state.
12. Before the next task and after acceptance, apply the shared context
    policy to the next authorized packet. A session worker returns evidence
    to this owner. If there is no next packet, finish without dispatch.
    When assessment selects fresh rollover preparation, require the versioned
    durable checkpoint, same repository/objective, one destination writer,
    confirmed source stop-writing, lineage/idempotency/anti-recursion, and the
    runtime adapter's separate mutation gate. The source delivery owner stops
    writing; the destination takes over only after dispatch and verified acceptance.

For concurrent workers, dispatch the fixed independent set once, continue
parent-owned work, and use one supported wait-for-any/mailbox wait rather than
polling each worker. Workers should emit only a blocker needing a decision and
one final receipt. Integrate completed receipts while remaining workers
continue, and reuse the original worker for bounded follow-up when safe.

## Stop Conditions

Stop dependent actions for unresolved product, source, scope, ownership or
authority conflicts, newly material or unresolved security/data risk requiring
user judgment, or insufficient verification for high-risk changes. A risk-domain
name alone does not block authorized, bounded work whose decisions and required
verification are resolved. Preserve destructive intent, preview and recovery
safeguards and exact action authority from the shared contract.

Do not stop merely because one internal phase completed. When review and scan
results are clean, continue to the next safe read-only or already-authorized
phase. After a fix, choose proportional code/security re-review from the
affected boundary; always repeat complete exact-head Merge Review for a changed
change-request head.

## Output

Apply **Orchestrator reporting** in the context-continuity policy. Report to
the user at a decision or task end. Explain the recommended choice or next
step and why. For a verified final objective, state completion without
inventing another task. Workers return evidence to the Orchestrator.

- Delivery status
- Files changed
- Verification evidence
- Review or gate result
- Review closure rounds used
- Remaining risk
- Next human gate, if any

- Lesson candidates: apply the Codex knowledge policy through the shared adapter above; write none when no candidate applies.
