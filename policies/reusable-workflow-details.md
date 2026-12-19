# Reusable Workflow Details

These are Codex operation details selected by the trigger table in
[reusable-workflow-contract](reusable-workflow-contract.md). Follow
[fixed Core loading](core-contract-loading.md) first. Shared obligations are
authoritative in fixed Core; the seven legacy headings remain compatible.
Source/plugin docs paths resolve from the package root; filesystem docs paths
resolve from `${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}`.

## Contract-Preserving Capability Selection

Read Core [wf-capability](../vendor/engineering-workflow-core/contracts/workflow.md#wf-capability).
For thread operations, follow
[Thread Capability Discovery (source/plugin)](../docs/native-runtime-capabilities.md#thread-capability-discovery);
filesystem installs read the same section of
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/docs/native-runtime-capabilities.md`:
complete initial/deferred discovery, namespace/schema selection and response
readback. Initial missing tools and unobservable facts are not unavailable.
Use the actual skill and documented surface; do not invent a runtime mapping.

## Protected Boundaries

Read Core authorization/stops and the applicable review/exact-head documents.
CLI/Desktop adapters retain identity, authority, complete schema, validated
responses and post-operation readback. Native dispatch does not bypass applicable
role/model qualification. Memory recall is not M1/MG1 management; keep its
specialized data contracts and default-off boundaries. No automatic backend
switch, dual write, enablement, migration or deletion follows from these policies.

## Contextual Prompt Composition

Read Core [wf-delegation](../vendor/engineering-workflow-core/contracts/workflow.md#wf-delegation).
Use [model selection](model-selection-policy.md), [delegation](agent-delegation-policy.md),
[multi-agent integration](multi-agent-integration-policy.md) and the applicable
orchestration skill for class/tier/profile, actual model/effort, parent sandbox,
qualification, ownership and main-agent verification. The parent selects a
sufficient evidenced role; shared sandbox/approval is allowed and is not separate
read-only technical isolation. Required independent review also follows
[reviewer selection](agent-delegation-policy.md#codex-required-independent-reviewer-selection)
and fixed Core's complete effective read-only conditions or its explicit exception.
Keep a traceable authorized brief; workers do not inherit external-write rights.

## Decision And Stop Conditions

Read Core authorization/stops and [human gates](human-gate-policy.md).
After failed acceptance, use model-selection-policy.md's 返工分類、升級與續行 and
[context continuity](context-continuity-policy.md). Two unfinished review/fix rounds
trigger reassessment, not automatic task creation or a lower quality threshold.
Classify environment/data/permission failures separately from reasoning failures.

For this repository's selected GitHub profile, the order remains: content review
and required CI → authorized receipt publication/readback → dedicated App
verification → final live merge readback. The receipt's App verdict cannot be its
own publication prerequisite; receipt publication does not authorize merge or
change runtime automatic-approval rules. Other projects select their own overlay.
A skill-caused stop cites the actual SKILL.md clause and checks existing authority;
tool denial is classified and never bypassed or reported as completion.

## Shared Phases

Read the full Core workflow and [engineering adapter](engineering-workflow-contract.md).
Use applicable planning/implementation/review/docs skills; retain actual diff,
commands/results, findings/dispositions, DoD and checkpoint evidence. Formal gates
remain reserved for commit/PR/merge readiness or explicit policy blocking decisions.

<a id="engineering-methods"></a>
### 工程方法

先按使用者要的成果選法，再讀對應小節。複合任務按相依順序分段選法。
只問原因時，即使描述含「修復」，仍維持唯讀。指定審查走既有審查入口。
選法不改變權限、角色、必要驗收或停止條件。

#### Investigation

只查原因、影響或可行性時，列出可被推翻的解釋，沿公開介面追到擁有行為的來源。
用反例或另一項獨立觀察排除替代解釋。回報位置、事實、推論與未知。
證據不足就指出缺少的觀察，不修改目標或擅自啟動修復。

#### Bug Fix

既有行為違反契約且要求修復時，先在相符環境固定最小失敗輸入及預期結果。
用觀察排除其他原因，僅修正有證據支持的根因。用同一輸入證明先失敗後成功，
另驗相鄰邊界。無法重現就說明差異及剩餘風險，不把猜測當成已修復。

#### Feature

要求新行為時，先列出輸入、輸出、錯誤及相容性範例，追蹤資料經過的介面。
以最小可用變更串起需求、實作、文件及對應測試。驗新舊輸入和拒絕路徑。
遇到會改變既有承諾的未決取捨，先暫停相依變更。

#### Refactoring

只換內部結構時，先固定正常、空值、錯誤及可觀察副作用。逐段調整並用相同輸入
比對前後結果。若差異揭示原有缺陷，分開說明，不把改變行為混入重構。

#### Performance

單次效能問題先固定資料量、環境、狀態、負載及正確性檢查。依剖析結果定位瓶頸，
依目標重複量測，冷啟動每次還原相同初始條件，暖態才先預熱。分開回報樣本、分布和代價。無法重現或差異落在噪音內，
保留基準並說明限制，不宣稱加速。

#### Hillclimb

持續改善時，先固定一個主要指標、方向、不可退化條件、預算及停止規則。
每輪只改一個主要因素，配對量測並保存失敗與反證。退化方案不採用。
達標、預算耗盡或沒有新假設時停止。提出取捨與可重播輸入，採用仍走原交付流程。

## Runtime Differences

CLI and Desktop use only their currently documented capabilities and compatible
fallback. Thread/session/worktree/schedule operations need their own authority,
current schema and readback under
[native capabilities (source/plugin)](../docs/native-runtime-capabilities.md);
filesystem installs read
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/docs/native-runtime-capabilities.md`.
They do not replace repository artifacts or authorize lifecycle operations.
Missing delegation uses one writer; missing session APIs uses manual checkpoints.
Never borrow another surface's qualification.

## Review And Merge

Read full Core review/security and exact-head when triggered, plus the applicable
code-review/docs-review/deep review and formal gate skills. Preserve findings and
all dispositions, sufficient independent reviewers, proportional fix review and
new-head complete range review. [Review artifact](review-artifact-policy.md),
[security escalation](security-review-escalation-policy.md) and the selected
[GitHub profile](github-exact-head-enforcement-profile.md) remain Codex overlays.
Review/gate evidence grants no external-write authority.
