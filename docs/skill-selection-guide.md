# Skill Selection Guide

Describe the work in ordinary language. The task-performing agent, including
the main coordinating agent, must select the smallest applicable existing
workflow; you can still name a skill or method explicitly. This guide explains
that contract and provides a reference for manual selection. It does not prove
that a runtime exposed, loaded or executed a skill successfully.

## Natural-Language Entry

先看需求要交付什麼。要找原因就唯讀調查，要恢復既有行為就重現後修復。
新增行為要驗相容性，重構要比對等價性。單次效能問題先量測瓶頸，連續改善則逐輪比較。
見[六種工程方法](../policies/reusable-workflow-details.md#engineering-methods)。
現有入口負責選擇技能及驗收。這些方法補充如何取得工程證據，無須另裝技能。

維護本庫時配合 [S1～S4 清單](plans/graph-baseline.md)選擇檢查。
調查與修復時追查輸入及輸出，先遮蔽敏感內容再提供證據。
功能與重構要測試未授權操作會被拒絕，核對程式、文件與安裝副本是否一致。
效能與逐次改善先訂呼叫次數、並行與停止條件，不用真實服務做預設測試。
涉及多種方法時，保留各自適用的限制。

用日常語言描述工程目標，不必先背技能名稱。主／協調 Agent 與執行 worker 都依
當前需求、專案規範及可用來源選最小工作流；明確指定技能或方法仍受尊重。
以下四段須分開查核，不能把「有列出技能」當成「已按技能完成」。

| Stage | Required evidence or action |
| --- | --- |
| Discovery | Identify current names, descriptions and source locators from the runtime or supported bounded discovery. Metadata is a selection hint, not a loaded body. |
| Trigger | Match the actual objective and project rules to existing skill triggers. A clear task does not require an orchestration or Loop entry first. |
| Selection | Choose the smallest applicable workflow and one accepted source. Honor explicit selections and resolve material source ambiguity before dependent work. |
| Execution | Read that source's complete `SKILL.md` and triggered dependencies before dependent actions; retain verification, review, evidence and operation-authority requirements. |

例如「修正這個小 bug」通常對應 `implementation-slice`；「只審查這份差異」對應
唯讀 review primitive；缺實質需求先用 `planning` 釐清；有界交付與保存任務的
接續則使用既有 delivery／continuation 工作流。只追問真正缺少的決策，不為
已清楚的工作新增規劃關卡。Loop 只由明選、已識別的當前 loop 接續，或適用於
本目標的專案規範觸發；無關歷史 loop 檔案不觸發。Deprecated aliases 保持
explicit-only，手動指定時保留既有 routing。

重名技能須依使用者選擇、有效專案指引及來源證據辨識，將本體與依賴綁在同一
來源配置；不得拼接本體或因 basename 相同就改讀另一安裝。無法解決的實質來源
歧義先澄清；缺必要技能、本體或依賴就回報精確缺口，停止相依步驟，只續行獨立
且已授權工作。不自動安裝替代品，也不假稱讀過。未使用的選用技能不構成前置。
選取技能不授予修改、委派或外寫權。

For example, a small bug uses the focused implementation route; an ordinary
review uses a read-only primitive. Clarify only material missing requirements
through planning. Use existing delivery or continuation workflows for those
objectives. Loop requires explicit selection, continuation of an identified
active loop, or project policy for this objective; unrelated historical files
are insufficient. Deprecated aliases remain explicit-only with their existing
manual routes.

For duplicate names, use the user's choice, applicable project instructions and
source evidence to bind the body and dependencies to one source layout. Do not
merge bodies or switch installations by basename. Clarify unresolved material
ambiguity before dependent work. Report a missing required skill, body or
dependency and stop that step; continue only independent authorized work. Do
not install replacements or claim unread content was loaded. Unused optional
skills are not prerequisites. Selection grants no edit, delegation or external
write authority.

The [shared selection contract](../policies/reusable-workflow-contract.md#default-skill-selection)
defines these requirements. The [Issue #345 acceptance plan](plans/issue-345-natural-skill-selection.md)
records proposed cases and partial historical observations, not complete runtime
qualification. Keep discovery, selection, actual reads and subsequent effects
separate in evidence; offline checks do not establish live behavior.

## 選擇契約與執行方式

下表選出適用技能的必要契約；一般規劃、實作、文件與審查可由模型直接完成，
或採用符合契約的原生／內建／本地方式，不必因入口不同重做同一工作。
先讀所選技能與[共用選用規則](../policies/reusable-workflow-contract.md#contract-preserving-capability-selection)，
保留必要步驟、工具、證據、輸出及 gate。直接呼叫一般技能也適用，不必先啟動
`project-orchestrator`；使用者指定技能或方法時仍依其要求。

只檢查當次相關能力，不掃描整套環境，也不依模型自評認定品質等價。能力未知或
不相容就使用既有安全流程；部分相容則保留有效證據並補足缺口。原生 review
只有 PASS 時，不能藉由重排欄位取得 gate 通過。持久記憶的 scope、backend、
寫入與刪除仍由專屬資料契約控制，不因可用原生 recall 而切換。

這是執行自由度的相容性調整，不保證模型行為或效能。
代表性[契約審查案例](loops/issue-232/selection-cases.md)區分預期判定與實測證據。

## Fast Decision Table

| Situation | Use | Why |
| --- | --- | --- |
| The change is one clear coding task. | `implementation-slice` | Focused implementation with read-before-write inspection, scoped edits, verification, and diff review. |
| The change is documentation alignment or a docs-only update. | `docs-update` | Updates docs from verified code, specs, plans, or behavior without introducing a broader delivery workflow. |
| You need ordinary read-only feedback on code or mixed changes. | `code-review` | Routine review primitive for correctness, regressions, contracts, and missing tests. |
| You need ordinary read-only feedback on docs-only or docs-dominant changes. | `docs-review` | Routine documentation review primitive for accuracy, stale names, links, unsupported claims, and structure. |
| The code or mixed diff is security-sensitive, release-sensitive, packaging-related, migration-related, or cross-module. | `code-review-deep` | Higher-scrutiny review primitive for material risk. |
| A workflow needs a formal blocking decision before commit readiness, PR readiness, merge readiness, or an explicit repo-policy gate. | `code-review-gate` or `docs-review-gate` | Formal gate adapters route to the right review primitive, record evidence, and block on unresolved MUST-FIX findings. |
| A branch needs base-to-head merge quality review. | `merge-review` | Reviews scope, DoD, verification and coherence for the exact content range. Provider enforcement follows the explicitly selected repo profile; pre-commit verdicts remain input only. |
| A branch needs a formal readiness decision before PR handoff, merge readiness, or final approval. | `merge-readiness-gate` | Records exact-head content readiness separately from optional provider CI/receipt/readback requirements. |
| The user explicitly selects a durable loop, the request continues an identified active loop, or repo policy requires it for the current objective. | `loop-engineering` | Routes from durable loop state through existing phase skills, verifies current evidence and stops at real human gates. |
| Codex should classify the next safe action or run a bounded review/fix closure loop. | `project-orchestrator` | Routes between planning, implementation, docs update, review primitives, formal gates, continuation, or human decision. |
| Codex should carry a bounded objective through discovery, implementation, verification, review, docs sync, and PR readiness. | `project-delivery` | Delivery workflow for multi-step but bounded objectives that still stop at the next human gate. |
| A bounded milestone should be checked and advanced across repeated invocations until complete or blocked. | `milestone-continuation` | Upper-layer loop that checks task completion, selects the next ready task, and routes through existing workflows without owning runtime scheduling. |
| Shared orchestration selected a bounded task and the user wants one separate, resumed, or forked Codex CLI session. | `cli-session-handoff` | Thin CLI control-plane adapter over documented stable non-interactive start/resume plus the observed and locally qualified public-help fork form, together with a manual exact-UUID interactive-fork handoff; the executor path validates the exact clean worktree and sandbox, while interactive fork directory reuse remains explicit. |
| Codex Desktop should coordinate shared delivery with user-owned Desktop tasks, threads, worktrees, or scheduling. | `desktop-project-delivery` | Thin Desktop control-plane entry point over shared project delivery and subagent semantics. |
| Shared orchestration has selected a bounded handoff and Codex Desktop should choose its task/thread/worktree execution mode. | `desktop-thread-delegation` | Thin Desktop control-plane adapter that can use runtime thread tools when authorized, while falling back to the already selected task brief or continuation prompt. |
| The user explicitly asks to create or rename a sidebar section, move an exact task/project, or reorder/delete exact sidebar identities in Codex Desktop. | `desktop-sidebar-organization` | Separate Desktop-only organization control plane with fresh discovery, exact-ID dry-run, explicit authority, readback, and fail-closed fallback. |

The three older Desktop-named gates remain installable only as deprecated
compatibility aliases:

| Compatibility name | Prefer | Contract |
| --- | --- | --- |
| `desktop-spec-plan-gate` | `planning` | No Desktop callable; preserves existing prompts while routing to shared planning and DoD behavior. |
| `desktop-implementation-gate` | `code-review`, `code-review-deep`, `docs-review`, then the matching shared formal gate when required | No Desktop callable or separate integration decision. |
| `desktop-pr-merge-gate` | `merge-readiness-gate` | No Desktop callable or separate merge decision. |

These aliases disable implicit invocation with `agents/openai.yaml` while
retaining explicit use. New workflows should not select them. Use
`desktop-project-delivery` only for the Desktop delivery entry point and
`desktop-thread-delegation` only for the Desktop task/thread/worktree control
plane. Use `desktop-sidebar-organization` only for an explicitly requested
sidebar organization action; it is not a task creation or navigation adapter.

## Runtime Entry Boundary

Codex CLI enters shared skills directly. In either runtime, start with the
current task and use native subagents for bounded work. For daily work, we recommend
[`--native` for new filesystem installations](../README.md#filesystem-installer).
It includes review, delivery and shared gates. No separate session adapter is needed for that work.

For a multi-task objective, [assess the next task](context-continuity.md)
before work and after acceptance. The `--orchestrated` installation includes
both CLI and Desktop handoff adapters. Keep ownership when delegating a
worker. Transfer it only after the successor verifies and accepts a checkpoint.

For a separate authorized session, use the relevant adapter in the table above.
Check the [live capability contract](native-runtime-capabilities.md#thread-capability-discovery)
before dispatch. A CLI `/app` or `codex app <path>` transition does not change
authority, verification or completion. If the required adapter is absent,
use a self-contained handoff prompt or continue within the authorized task.
Keep the parent responsible for integration, review and completion.

## Review Primitive Or Formal Gate

Use review primitives for ordinary feedback:

- `code-review` for code or mixed diffs.
- `docs-review` for docs-only or docs-dominant diffs.
- `code-review-deep` for high-risk code or mixed diffs.

Use formal gates only when the workflow needs a blocking readiness decision:

- `code-review-gate` for code or mixed commit readiness, PR readiness, merge readiness, or explicit repo-policy gates.
- `docs-review-gate` for docs-only or docs-dominant commit readiness, PR readiness, merge readiness, or explicit repo-policy gates.
- `merge-readiness-gate` for branch readiness before PR handoff, merge readiness, or final human approval.

Formal gates are evidence and decision layers. Reuse a primitive result when its
diff, scope, source assumptions and verification remain valid; entering a gate
alone does not require another complete review. A changed request head still
requires complete exact-head Merge Review. Gate evidence does not authorize
commit, push, merge, deploy or other external actions.

## Routine Versus Deep Review

Use routine review when the likely failure modes are local to the changed files and can be evaluated from the ordinary diff, nearby tests, and repo instructions.

Use deep review when the change has material blast radius, hidden failure modes, or evidence that needs to be challenged instead of accepted at face value.

| Review need | Routine choice | Deep choice |
| --- | --- | --- |
| Working-tree or patch review | `code-review` | `code-review-deep` |
| Base-to-head merge quality review | `merge-review` | `merge-review-deep` |
| Docs-only or docs-dominant review | `docs-review` | Usually stay with `docs-review`; escalate only if the docs encode high-risk operational, security, migration, release, or compliance guidance. |

Routine review is usually enough for:

- small parser, UI, docs, or configuration fixes with narrow ownership;
- changes covered by focused tests or clear manual verification;
- non-release docs updates that do not change public contracts or operational instructions;
- follow-up fixes where prior findings are local and directly verifiable.

Deep review is appropriate when the diff touches or depends on:

- credentials, permissions, identity, tenant boundaries, sensitive data, payments, or billing;
- migrations, persistent data, rollback paths, deployment, infrastructure, or release readiness;
- dependency supply chain, packaging, file upload, parsing, external APIs, cryptography, or randomness;
- cross-module contracts, concurrency, idempotency, observability, or failure handling;
- stale review artifacts, summarized evidence, or prior blocker closure that needs source-level re-checking.

When unsure, start with routine review and escalate only the risky surface. For example, a docs-only README link fix should use `docs-review`; a release guide that changes rollback instructions may still need deeper scrutiny because the operational consequence is larger than the text diff.

## Focused Work Or Delivery Work

Use focused skills when the next action is already clear:

- `implementation-slice` for a bounded code change.
- `docs-update` for a bounded documentation change.
- `planning` when the scope, DoD, or verification strategy needs to be defined before editing.

Use orchestration or delivery skills when Codex must decide or coordinate multiple steps:

- `loop-engineering` for explicitly selected or repo-required durable loops.
- `project-orchestrator` to choose the next safe action, route work, or run a bounded review closure loop.
- `project-delivery` to advance a bounded objective through implementation, verification, review, docs sync, and PR readiness.
- `milestone-continuation` to keep a bounded milestone moving across repeated invocations by checking the current task, selecting the next ready task, and stopping at human gates.

For independent tasks and sidebar actions, use the
[runtime entry rules](#runtime-entry-boundary) and the table above.

Do not add a Desktop-prefixed gate after these entry points. Planning, ordinary
review, formal review gates, merge readiness, Goal evidence, subagent
delegation, and completion semantics remain shared. Goal state is coordination
context, not repository completion proof.

Use `project-delivery` for ordinary bounded delivery; autonomous continuation
and baseline subagents alone do not require a ledger. Use `loop-engineering`
when its durable contract is explicitly selected or required. Use
`milestone-continuation` for repeated milestone progress from task state, and
`task-continuation` when the immediate goal is selecting a next task or handoff.

Read only the selected operation references in the loop and runtime-adapter
entry points. Candidate qualification, optional memory, GitNexus and scan
recovery have separate triggers; moving them out of the entry point does not
relax their contracts when applicable.

`loop-engineering` must remain a thin entrypoint. It does not replace implementation, documentation, review, formal gate, continuation, milestone, or Desktop delegation skills. It should classify, route, report, and stop rather than invent a second execution engine.

## Desktop Thread Delegation

Use `desktop-thread-delegation` only for an authorized Desktop operation on
a user-owned task. Shared subagent delegation remains available independently.
Scheduling belongs to `desktop-project-delivery`. See the
[capability evidence requirements](runtime-compatibility.md) for the callable,
version or verifiable source, request, response, mapping and verification date.

Validate target identity, permission/auth failures, and the actual response at
the call site. Current creation responses distinguish an immediate `threadId`
plus `hostId` from a queued `clientThreadId`; do not infer current schema from
historical examples. Desktop Runtime Wrapper V1 is retired and provides no
runnable or importable workflow path.
Use `wait_threads` only as bounded, host-aware observation when exposed; its
compact snapshots are not shared-subagent semantics or completion evidence.

## Desktop Sidebar Organization

Choose `desktop-sidebar-organization` only for the exposed Desktop sidebar
control plane. Start with fresh `list_threads` and/or `list_projects`, build a
dry-run plan from exact runtime IDs, and fail closed on stale, duplicate,
missing, queued, or incomplete identities. Titles and summaries are untrusted
display text. CLI/manual fallback returns the exact plan without claiming that
a sidebar mutation ran; it must not create or navigate a task, scrape UI or
private state, or start a daemon.

## Merge Readiness

Use `merge-review` when you want read-only base-to-head review of merge quality and DoD alignment.

Use `merge-review-deep` when the branch is high-risk, release-sensitive, or policy-required.

Use `merge-readiness-gate` when the workflow needs a formal readiness state before PR handoff, merge readiness, or final approval. The gate can report readiness, blockers, residual risk, and the next human decision; it does not authorize commit, push, merge, deploy, platform comments, review submissions, or other external writes by itself. Before any authorized merge or platform-side mutation, confirm the head SHA has not changed and no blockers remain.

## Rule Of Thumb

Start with the smallest direct skill. Move to orchestration, delivery, deep review, or formal gates only when the task scope, risk, or repo policy needs that extra structure.
