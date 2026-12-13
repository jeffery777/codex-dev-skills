# Context Continuity And Fresh-Context Rollover

This guide defines the public `loop-context-continuity/v1` contract introduced
for Issue #165. It is additive to the existing loop ledger and does not migrate
or reinterpret existing V1/V2 ledger events.

## 長期專案如何接棒

使用檔案安裝時，單一話題可選 `--native`。需要獨立 CLI 或 Desktop 話題的長期專案，
可選 [`--orchestrated`](../README.md#installation)。已使用 Plugin 的設定檔無須重複安裝。
兩種方式都由協調者在任務開始前與驗收後評估，沒有背景監控程式。

1. 從計畫、Git 和驗收結果找出同一目標內已就緒的下一項工作。若已完成，結束交付。
   若有待決事項，保留待辦狀態，不從其他 Issue 補工作。
2. 核對當次可見的上下文資訊。無法取得時填 `null`，不要猜剩餘百分比。
   結合重複讀取、過時假設及下一項工作需要的資料量判斷。
3. 小幅延續留在原話題。大量且可分開的調查交給子代理。需要獨立生命週期的工作
   才使用獨立工作階段，由原協調者整合。只有整個後續目標要接棒時才準備全新話題。
4. 交接前核對成本及品質比較、授權、工具、工作目錄、穩定識別碼與防重送紀錄。
   缺少實測比較時，先在原話題重讀可靠來源。不要為了通過判斷填入範例數字。
5. 原協調者停止寫入。新話題只接收交接紀錄、必要來源及授權範圍，先唯讀核對
   專案、分支、提交、工作目錄與責任。記錄接收端 ID、摘要值、版本及下一項工作，
   確認後才接手。排隊不等於接手。結果不明時先查原請求，不能重送或逕自恢復寫入。

Desktop 另開話題需使用者明確要求，向其他話題傳訊需明確許可。核對既有授權是否涵蓋
這次動作。CLI 隔離執行仍由原協調者核對並整合，不能把發布權交給子工作。
缺少可用接口時留在原話題，或提供可貼入新話題的交接內容。

## 如何避免只交接眼前的一項工作

假設六階段專案已完成前兩項，第三項是索引驗證。交接時只寫「驗證索引」，
接手者可能在驗證後就結案。請保留六項及其順序，標出前兩項的驗收證據，
第三項的進度和後三項的待辦狀態。第三項驗收後，更新計畫並核對第四項。

1. 協調者從已核准的需求建立有版本的計畫。依[範本](../templates/orchestration/context-continuity.template.yaml)
   填寫 `project_plan`，把該欄位的值單獨保存為可獨立核對的 YAML 檔。記錄授權來源與限制、
   待決事項影響的階段、上次回報及下一步理由。公開專案不應收錄私人執行紀錄。
2. 依序列出已驗收的 `completed` 階段，再列第一個未完成階段及其餘 `pending` 階段。
   第一個未完成階段可為 `active`、`pending` 或 `blocked`。除待執行項外均須附證據與版本。
   階段 ID 不可重複或含冒號。下一項用「階段 ID + `: ` + 工作內容」並與
   `task_boundary.next_task.packet` 一致。受阻時寫下解除條件，保留該項並設 `ready: false`。
3. 先用空的 `checkpoint: null` 核對計畫。從專案根目錄執行下列命令，
   兩個檔案都由操作者從可信位置選取，不依附件提供的路徑自動開檔。

   ```sh
   ./scripts/project-python skills/loop-engineering/scripts/loopctl.py context-health assessment.yaml --project-plan plan.yaml
   ```

4. 交棒時把結果的 `project_plan.sha256` 填入 `checkpoint.project_plan_sha256`，
   把 `completed`、`remaining` 的有序 ID 清單和計畫的 `next_packet` 填入交接紀錄。
   傳送完整計畫及交接紀錄。送出前與接收時都要重跑比對，核對 `source_compared: true`、
   兩個摘要值及實際證據。雜湊只能確認內容一致。若雙方沿用同一份不完整的摘要，
   仍可能漏項。應回查原始要求與核准修改的依據。
5. 每份計畫最多 128 個階段，正規化 JSON 最多 32 KiB，每段文字最多 512 個 UTF-8 位元組。
   超限時把詳細證據改為可核對的引用，保留所有階段。無法讀回或不一致就停止接手。
   核對接收者身分、版本、責任和授權後才移交回報責任。CLI 隔離工作者仍只回報給原協調者。
6. 全部階段都驗收且無待決事項時，把 `next_packet`、`next_reason`、`next_task` 和
   `checkpoint` 設為 `null`。協調者仍須逐項查驗並向使用者回報。工具不會替專案宣告完成。

## 協調者何時向你回報

需要你決策時，協調者會說明要決定什麼、影響哪些工作、可行選項，以及推薦方案與理由。
只暫停依賴該決策的部分。每項任務結束時，協調者也會直接回報結果和驗證依據。

| 情況 | 回報範例 |
| --- | --- |
| 需要決策 | 「舊版用戶端還在使用這個欄位。可以保留一版或立即移除。我建議保留一版，讓現有用戶端有時間升級。是否採用相容方案？」 |
| 單項結束，整體未完成 | 「匯入功能已通過單元測試，還沒驗證舊資料。建議接著測試舊格式，因為這是升級時最可能遇到的相容性問題。」 |
| 目前沒有可執行的工作 | 「建置成功，整合測試仍在排隊。建議等結果出來再判定是否可以交付，因為跨服務行為還沒驗證。」 |
| 整體完成 | 「任務已完成。新舊格式的匯入和回復測試均已通過，結果符合約定的驗收條件。」 |

子代理與獨立工作者向協調者回報。交接尚未確認時由原協調者向你回報，確認後由接手者負責。
接手者沿用已告知的結果與待決問題。建議不會擴大授權，已授權的下一步可直接繼續。

## User reports

The Orchestrator reports to you when a decision is needed and at task end.
Expect a specific question, options, consequences, a recommendation and its
reason. At a task boundary, expect the result and verification. If work
remains, the Orchestrator recommends the next action or development item
and explains why. A pending dependency is not completion. Once all agreed
criteria are verified, the Orchestrator explicitly reports completion and
does not propose unrelated work. The source reports until verified acceptance,
then the successor takes over. Workers report to their coordinator.
See [Orchestrator reporting](../policies/context-continuity-policy.md#orchestrator-reporting).

## Task boundaries

The Orchestrator checks the plan and evidence before each task and after
acceptance. There is no background monitor. For long projects with separate
sessions, use [`--orchestrated`](../README.md#installation) or the plugin,
one distribution per profile. Add this block to a completed assessment
when the next authorized packet is ready. Replace the example values.

```yaml
task_boundary:
  event: after-task
  next_task:
    objective_id: issue-123
    packet: Review the migration against the acceptance tests
    ready: true
    kind: integrated
    context_demand: large
```

Use `before-task` or `after-task` with the same top-level objective ID.
Match `packet` to `checkpoint.next_packet` when present. Use `next_task: null`
at completion or `ready: false` for pending work. Both suppress dispatch.
Unknown pressure is `signals.compaction_or_token_pressure: null` only in
boundary mode. Never infer a percentage from conversation length.
Without the block, existing inputs and the five decisions retain their meaning.

| Next task | How to use the additional `execution_mode` |
| --- | --- |
| `integrated` | Keep small related work here. Large demand with observed pressure can trigger a fresh assessment before any review round. Unknown benefit means reground here. |
| `independent` | For disjoint work with high noise or large demand under pressure, use `shared-subagent`. |
| `independent-session` | Use `independent-session-worker` only for a disjoint packet that needs a separate lifetime. The parent owns acceptance. Use a clean supported non-interactive route, without a transfer checkpoint. |

For a worker, compose a bounded brief from verified sources. Check user
authority for the exact target and operation. Start a normal CLI task without
`continuity_assessment` or use an explicitly requested Desktop creation.
Sending to another thread requires explicit user permission. Never retry an
uncertain dispatch before checking the original request. For a successor,
use `fresh-orchestrator` with a verified checkpoint. Record the destination ID,
digest, revision and next packet after read-only acceptance. A queued task
does not transfer ownership. Isolated CLI work still requires parent integration.
For a gate, unavailable route or replay, follow the
[shared policy](../policies/context-continuity-policy.md) before any action.

## Quick Assessment

Copy the installed template, replace every placeholder with current repository
evidence, and run the read-only command:

```bash
cp templates/orchestration/context-continuity.template.yaml /tmp/context-health.yaml
./scripts/project-python skills/loop-engineering/scripts/loopctl.py \
  context-health /tmp/context-health.yaml
```

The default `assessment_trigger_rounds` is `2`, but it is configurable. The
threshold only starts assessment. Output always reports
`automatic_rollover_authorized: false`, `runtime_action_performed: false`, and
`task_created: false`.

## Decision Evidence

| Decision | Required evidence |
| --- | --- |
| Continue | Context is healthy, no trigger is reached, or only token/compaction pressure is present. |
| Reground | Durable sources can be reread but the checkpoint, exclusive transfer, source stop-writing, safe runtime path, or measured benefit is incomplete. |
| Delegate | The high-noise packet is independent and has disjoint ownership; the current delivery owner retains integration. |
| Prepare fresh rollover | Same repository/objective, complete checkpoint, qualified measured comparison, clean supported automatic path, source stopped, destination unique, progress since prior rollover, and non-conflicting rollover identity. |
| Human gate | Product/source ambiguity, material risk, conflicting rollover ID, or repeat rollover without progress. |

The checkpoint digest is computed from canonical UTF-8 JSON with sorted keys.
Exact rollover replay is reported as a no-op and must not dispatch a duplicate
task.

## Fresh Create, Fork, And Delegation

```text
Parallel subagent:
- Goal: isolate an independent noisy packet.
- History: receives only its bounded task brief.
- Ownership: packet-only; main delivery owner remains active.

Fork:
- Goal: continue the same task with conversation history.
- History: copied according to the active runtime contract; an interrupted turn may be included.
- Ownership: sequential transfer for same-directory/worktree continuation.

Fresh rollover:
- Goal: escape stale/noisy context and bootstrap only from durable evidence.
- History: deliberately not copied.
- Ownership: source stops writing; destination becomes the sole delivery owner.
```

For Desktop, a fresh rollover uses an authorized `create_thread`. A local
target must already match the clean checkpoint branch/HEAD with exclusive
ownership. An explicitly requested worktree uses the checkpoint branch as an
explicit `startingState` and `onMissing: error`;
using `fork_thread` would retain history and therefore changes the requested
semantics. The destination verifies its exact branch and HEAD read-only before
writer ownership activates. For CLI, `fresh-continuation` is a new `codex exec --json` session
whose prompt is appended with the validated checkpoint. The executor accepts
only a clean non-interactive path, verifies canonical `origin` host/path identity, and
writes one atomic at-most-once ledger indexed by rollover ID and checkpoint
digest below the Git control directory before the session call. Ledger updates
use a non-blocking lock, descriptor-relative temporary file, atomic replacement,
and file/directory durability sync. A dirty or interactive CLI assessment selects a
manual/current-session fallback; the executor itself stops without a session
call and the surrounding workflow prepares that fallback artifact. IDE
has no assumed task control plane and uses the same safe fallback.

## Capability Matrix

| Capability | Desktop | CLI | IDE |
| --- | --- | --- | --- |
| Shared context assessment | Yes | Yes | Yes |
| Shared parallel subagents | When exposed | When exposed | When exposed |
| History-preserving fork | `fork_thread` | `codex exec fork` or manual `codex fork` | Only if publicly exposed and qualified |
| Fresh automatic path | Authorized `create_thread` | Clean non-interactive `fresh-continuation` | None assumed |
| Dirty worktree automatic fresh path | No | No | No |
| Missing control-surface fallback | Current task or prompt | Current session or prompt | Current session or prompt |

All runtime actions remain capability-detected and separately authorized. No
workflow depends on unpublished Desktop internals, private CLI state, UI
scraping, app-server clients, daemons, or sidecars.

## Migration And Compatibility

- Existing review/fix round limits continue to work. The new default means the
  second unfinished round requests assessment rather than automatic task
  replacement.
- Existing `start`, `resume`, `fork`, and manual interactive-fork CLI paths are
  unchanged. `fresh-continuation` is additive and requires a valid continuity
  assessment.
- Existing Desktop fork semantics are unchanged. Fresh rollover selects
  `create_thread` intentionally and does not redefine fork lineage.
- Existing loop ledger schema remains supported. Repositories may store the
  template or its digest in their own checkpoint artifacts without making it a
  protected event or authority receipt.
- Graph lineage is optional. Missing or conflicting projections do not change
  canonical repository decisions.

原生記憶共存時，fresh 僅描述未複製來源對話及既有交接語意，不自行保證目的端
沒有 Local Memories 或其他歷史影響。`new_context` 不取代 checkpoint、來源停止
寫入與目的端驗證。若評測要求只從指定 checkpoint 開始，還須確認目的端記憶狀態；
無法確認時標示 unknown，不能當成已隔離對照組。見
[原生記憶共存邊界](native-memory-coexistence.md)。

Rollback removes the new assessment/template usage and continues with the
v0.16.3 current-session, subagent, fork, and prompt paths. It does not delete
tasks, sessions, worktrees, runtime state, or repository history.

## Evaluation

```bash
./scripts/project-python scripts/eval-context-continuity.py
./scripts/project-python -m unittest \
  tests.test_context_continuity \
  tests.test_eval_context_continuity \
  tests.test_cli_session_handoff
```

The synthetic suite covers clean/dirty worktrees, interactive/non-interactive
CLI behavior, absent control surfaces, parallel delegation, repeated rollover,
unknown comparison input, and same-context versus fresh-rollover metric routing.
The fresh token total includes bootstrap overhead; a shifted cost or quality
regression fails qualification and selects regrounding instead. These values
are explicitly provenance-labelled synthetic fixtures, not empirical release
evidence. The v0.17.0 release attached a bounded same-objective paired run with
raw results, measurement method, quality rubric, and all listed metrics in
`docs/loops/issue-165/paired-run-evidence.md`; its stated limits remain part of
that historical release evidence.
