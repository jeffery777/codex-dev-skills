# Loop Engineering

Loop engineering in this repository means a bounded, evidence-driven agent workflow that repeatedly decides what to do next, routes to the smallest existing skill, verifies the result, reviews or gates when appropriate, and either continues, hands off, stops for a human gate, or completes only when evidence proves the objective.

The user-facing entrypoint is `loop-engineering`.

## 動態重排與恢復

依 [P6 計畫](plans/task-recovery.md)及[操作說明](../skills/loop-engineering/references/task-recovery.md)，
用 `recover` 查閱受影響的決策、待讀回操作與保留的工作。只輸出離線建議，不會自動重送或轉移寫入權。

合成案例涵蓋需求、工作者失敗、版本漂移、交接、外部結果及複合事件。
另以四類各兩題的去識別需求重建決策，預先固定每題兩項工作與唯一合法選項。
首輪交接題誤用了另一項工作的路徑，造成額外占用。保留該次失敗並修正資料轉換後，整組重跑一次。
八題原始建議與八題輔助決策的選取集合均與基準及獨立可行表相符。
結果限於這些離線選項，未量測實際派工效益或端到端加速。

## 唯讀任務協調

[任務協調計畫](plans/task-coordination.md)在相同截止點比較原始建議、現行決策與輔助後決策。
依[操作說明](../skills/loop-engineering/references/task-coordination.md)提供已獨立核實的離線情境。
`coordinate` 列出直接前置缺口、證據、資源競爭及餘額。它不改變既有派工方式。

[固定案例與配對條件](plans/task-coordination-cases.md)涵蓋六類工程方法各兩題。
首輪因輸入未同步重建而排除。第二輪只比對選項和人工介入，未記錄未選理由。
第三輪核對未選理由，但未單獨記錄入選角色。第四輪沿用同一批 12 題，
按預先固定的角色與限制逐項評分。原始建議與輔助後決策均選出和基準相同的任務與角色，
未發現無據阻擋，五類新增事件均為零。題目來自實際 Issue，資源限制為模擬，僅評估查讀規劃，
無法推論實際派工、長期效益或 Desktop 執行結果。

在固定的互不相交唯讀任務上暖機一次、量測五次，12、64、256 項的中位數
分別為 0.20、1.81、22.63 毫秒。僅含記憶體內情境驗證與比較，不含 Git、檔案與輸出。

## 唯讀證據圖

依[P4 計畫](plans/evidence-graph.md)比對離線證據。[合成範例](plans/evidence-graph-example.json)
包含來源掃描與新增清冊。從專案根目錄執行下列命令。第一個命令退出 0，
後兩個退出 3，因為清冊尚無對應收據。資料格式和限制見[操作說明](../skills/loop-engineering/references/evidence-graph.md)。

```sh
./scripts/project-python skills/loop-engineering/scripts/evidencectl.py graph validate docs/plans/evidence-graph-example.json
./scripts/project-python skills/loop-engineering/scripts/evidencectl.py graph gaps docs/plans/evidence-graph-example.json
./scripts/project-python skills/loop-engineering/scripts/evidencectl.py graph explain docs/plans/evidence-graph-example.json source --format markdown
```

### 證據圖效能

以 Python 3.12.9 執行 `./scripts/project-python scripts/benchmark-evidence-graph.py`。
合成任務按序依賴前方節點，建圖、相依缺口傳播與單次追溯各預熱一次，量五次取中位毫秒，
另量 tracemalloc 峰值。基準後沿用 P3 的兩倍加 1 ms、兩倍加 65536 bytes 調查門檻。
下列兩次程序均在門檻內。限記憶體內的合成圖，不含原生轉接、檔案、收據比對或輸出成本。

| 節點／邊 | 建圖 ms | 判定 ms | 追溯 ms | 基準 → 重測峰值 bytes，依前三欄排序 |
| --- | --- | --- | --- | --- |
| 100／500 | 0.778 → 0.773 | 0.169 → 0.175 | 0.033 → 0.037 | 319672／35992／13592 → 319672／35992／13592 |
| 1000／5000 | 7.516 → 7.887 | 1.805 → 1.678 | 0.451 → 0.410 | 3742244／506200／77968 → 3742244／506200／78000 |
| 10000／100000 | 194.243 → 219.536 | 23.259 → 25.230 | 6.227 → 6.550 | 41538948／5117416／1169072 → 41538948／5117416／1169072 |

## 唯讀任務圖

[階段計畫](plans/graph-engineering.md)的 P3 使用既有 V2 帳本、規格與任務清單。
從 Git 根目錄執行，將範例中的帳本和任務代號換成實際值。

```sh
./scripts/project-python skills/loop-engineering/scripts/loopctl.py graph validate ledger.yaml --repo-root .
./scripts/project-python skills/loop-engineering/scripts/loopctl.py graph ready ledger.yaml --repo-root .
./scripts/project-python skills/loop-engineering/scripts/loopctl.py graph explain ledger.yaml T1 --repo-root . --format markdown
```

預設輸出 JSON，可改用 Markdown 的 JSON 程式碼區塊。validate 驗證來源與重播，
show 列出各任務，order 依依賴關係排序，blocked 顯示未結案任務的阻擋原因。
dependencies、dependents 和 explain 需指定任務，前兩者分列直接與全部可達節點。
manifest# 和 ledger# 後接 JSON Pointer，依輸出的 SHA-256 核對相同檔案後查閱。
引用可定位範圍、驗收、驗證、證據與阻擋紀錄。分享輸出前仍須檢查任務與責任人識別。

ready 只列目前符合狀態、依賴、必要欄位、人工關卡與認領限制的候選。
以查詢當時的時鐘判斷租約，逾期仍須明確處置。conflicts 按 POSIX 路徑字面正規化後
相同的 scope.in 或 ownership.expected_paths 分組，列出每個成員的首個對應位置。
已完成但仍有有效或逾期未處置認領的任務仍占用資源。兩個候選也可能互相衝突。
未展開目錄、萬用字元、符號連結或大小寫別名。查詢無法證明可平行或取得授權，
不派工、不連網、不變更帳本，不需要 GitNexus。輸入錯誤回傳 2，先核對來源與事件歷史。

每檔上限 4 MiB，YAML 每份最多 350,000 個節點、深度 64、禁用別名。
最多 10,000 任務、10,000 事件、100,000 依賴邊，帳本位元組數乘事件數上限
512 MiB。圖識別限 256 個可列印字元，資源限 1,024 字元，JSON 上限 8 MiB。
任一限制都可能先達到。進行中須符合目前分支及提交，終止後沿用既有祖先審計條件。

### 效能紀錄

以 [P2 方法](../evals/engineering-methods/README.md)固定同機 Python 3.12.9 的鏈狀圖，
執行 `./scripts/project-python scripts/benchmark-task-graph.py`。每步預熱一次，
五次取中位毫秒，另量一次 tracemalloc 峰值。首次基準後、修正重測前設定調查門檻為
耗時超過基準兩倍加 1 ms，或峰值超過兩倍加 65,536 bytes。表內依序為基準與重測，
兩次峰值相同。限記憶體內的各步驟，不涵蓋 YAML、Git、非空事件重播或 CLI 總時間。

| 節點 / 邊 | 清單 ms | 空歷史重播 ms | 拓樸 ms | 上游 ms | 四步峰值 bytes |
|---|---|---|---|---|---|
| 100 / 99 | 0.210 → 0.246 | 0.572 → 0.714 | 0.056 → 0.060 | 0.012 → 0.013 | 45240 / 78848 / 15808 / 10504 |
| 1000 / 999 | 2.186 → 2.252 | 6.029 → 5.896 | 0.599 → 0.552 | 0.122 → 0.115 | 513652 / 943952 / 171064 / 41856 |
| 10000 / 9999 | 24.328 → 22.487 | 72.060 → 67.182 | 6.160 → 5.883 | 1.521 → 1.233 | 5037204 / 9549584 / 1584136 / 655624 |

## What It Adds

Select `loop-engineering` when the user explicitly requests its durable loop
workflow or repository policy already requires a loop spec, ledger or production
decision contract. Ordinary bounded delivery uses `project-delivery`; autonomous
progress or baseline subagent work alone does not activate the durable loop.

It adds a shared loop vocabulary:

- bootstrap from durable repository files;
- classify the current state;
- route to existing focused skills;
- verify and review evidence;
- update or prepare repo-owned loop ledger state when a target repository uses one;
- decide whether to continue, hand off, stop, or complete.
- assess context health after a configurable unfinished review/fix threshold
  and distinguish current-context regrounding, parallel delegation,
  history-preserving fork, and fresh-context rollover.

It does not add a scheduler, daemon, private Desktop runtime adapter, platform
writer, release bot, or replacement for existing phase skills. It may use a
native goal, shared subagents, a documented scheduler, or documented thread
tools only when the active runtime exposes that capability and the action is
within the user's authority.

## Relationship To Existing Skills

`loop-engineering` is the outer entrypoint. It keeps the existing skills independently usable:

- Use `implementation-slice` directly for one clear coding task.
- Use `docs-update` directly for a bounded docs sync.
- Use `project-orchestrator` directly when the main need is route selection or bounded review closure.
- Use `project-delivery` directly when the objective is one bounded delivery effort in the current session.
- Use `milestone-continuation` directly when repeated milestone wakeups are the distinctive requirement.
- Use `task-continuation` directly when the immediate need is next-task selection or a handoff artifact.
- Use review primitives and formal gates directly when the task is review or readiness evidence.
- Use Desktop-specific skills directly when user-owned Desktop task, thread,
  worktree, or scheduling control is explicitly intended.

Use `loop-engineering` for that explicitly selected or repo-required durable
contract. Its entry point loads only the selected operation references. A
`milestone-continuation` owner may drive repeated wakeups; the production
`continuation` phase selects `task-continuation` for the next bounded packet,
then the next decision selects that packet's implementation/review route.
There is no separate `milestone` request kind in the production router.

## Required Source Of Truth

A loop should have enough durable context to re-bootstrap without trusting chat memory:

- repo instructions such as `AGENTS.md`;
- a loop spec, project spec, issue, or implementation plan;
- task manifest or current task summary when multiple tasks exist;
- repo-owned loop ledger when repeated invocation, worker claims, or durable
  next-step decisions are needed;
- review evidence or gate reports when relevant;
- verification commands and expected artifacts;
- current git branch, status, upstream, and diff.

If those files do not exist, the first loop iteration should create or propose them instead of pretending the objective is already executable.

## Executable Contract

The installable `loop-engineering` skill includes a production loop core and
CLI. The core owns structural validation, legal task transitions, workflow
routing, completion guards, event integrity, and deterministic migration
decisions. Workflow eval fixtures must execute that production core instead of
copying its routing rules into a test-only grader.

The active skill must call `<skill-dir>/scripts/loopctl.py decide
<decision-input.yaml> --protected-history-sha256 <verified-digest-or-none>`
with a structured decision input and independently verified history state
before routing. The same core function therefore drives the active route and
the eval suite.

`migrate-v1` emits a read-only V2 preview whose first canonical event is a
`migration_snapshot`. The event embeds the validated V1 source and its canonical
hash, so semantic replay can reconstruct migrated task and claim state. Use
`migrate-v1 --spec <path> --manifest <path> --repo-root <path>` to bind the
generated preview consistently to the current git revision, contract digests, and every
migrated claim source revision. An unbound preview is inspection-only and must
not be adopted by hand-editing digests. Inspect all downgrade warnings before
adopting a bound preview; V1 `reviewing` state is blocked until work acquires a
new fenced claim. Recovery must first resolve the migration blocker and move the
task to `ready`, then acquire the claim before resuming `in_progress` and
`reviewing`.
The immutable `source_revision.migration_source_sha256` binds that anchor to
the V1 input; `previous_ledger_sha256` remains free to advance on each later
compare-and-swap write.
This is internal integrity evidence, not external origin authentication: git
identity, the reviewed diff, and an operator-supplied expected hash remain the
authority when stronger provenance is required.

Repo artifacts and runtime adapters have different authority:

- the loop spec and task manifest define the stable objective and task contract;
- validated state transitions and events define internally consistent operational task state;
- git, verification, review, and accepted platform state prove completion;
- goal, subagent, scheduler, hook, and thread state provide progress and
  coordination context only.

Replay is not authentication. Protected events for task acceptance, claim
revocation, gate satisfaction, and objective completion require both a bound
receipt in the event and exact current-session authorization outside repository
input. The receipt binds the complete protected payload, objective, source, and
scope. Preview exposes the protected action and receipt digest; verify the
underlying human or platform artifact, then pass those exact values to the live
`apply-event --write` command. A repo YAML field must never grant that authority.
Historical protected state is likewise integrity-only until the current
session verifies every receipt and supplies the exact protected-history digest.

## Security Scan Recovery

Security scan status, Goal status, and worker status are independent. The
scan-native context owns scan lifecycle. If the scan is still `running`, a
blocked Goal or a phase worker safety refusal is resumable capability state,
not a terminal scan failure.

- First refusal in any phase: use one replacement worker or the current session.
- Repeated refusal in the same phase: preserve the running scan and stop for
  exact parent scan-phase fallback authorization.
- Authorized fallback: pass the trusted CLI fallback flag, continue from the
  existing scan artifacts, and finalize only through the active scan workflow.
- Never abandon or fail a scan because a Goal projection is blocked, a worker
  refuses, partial artifacts exist, or a turn ends.
- A projected `report.md` is not completion while scan-native status is still
  `running`. For a sealed-manifest CAS error, canonicalize the manifest using
  sorted keys, two-space indentation, and a trailing newline, verify artifact
  hashes, and retry finalization on the same scan instead of opening a new one.

Authorization for parent scan-phase fallback is current-session input and must
not come from the decision YAML. If Goal must be resumed in the UI, resume it
without restarting the still-running scan.

If detailed commentary is hidden by the runtime, persist the details in durable
artifacts and use a fixed neutral heartbeat containing only running state,
phase, and bounded completion counts. Do not retry the hidden payload with
evasive wording. A display failure does not change scan-native or repository
state, and safe current-session work continues with bounded polling.

## Repo-Owned Loop Ledger

The repo-owned loop ledger is the baseline memory layer for loop engineering.
The loop spec and manifest own stable definitions, validated append-only events
own operational transitions, and the ledger exposes their reconstructable task,
claim, gate, and next-decision view. Git, verification, review, and accepted
platform state remain the completion evidence.

Use `templates/orchestration/loop-state-ledger.template.yaml` when a project
needs this durable state. Pair it with the existing loop spec, task manifest,
current task summary, iteration report, and task claim/lease templates.

V2a route contract version 2 keeps workflow class separate from cost-aware
capability tier. The four classes continue to bind sandbox and allowed work;
the ordered tier selects the minimum verified Luna, Terra, or Sol
model/reasoning mapping. Version 1 route inputs remain supported. Version 2
requires an explicit workload kind, chooses the lowest sufficient same-class
tier, records higher-tier cost degradation, and never silently substitutes a
lower tier for high-risk or exceptional work.

The ordered implementation path is Terra medium for routine work, Terra high
for complex bounded work, and Sol medium only for multi-trigger advanced work.
Terra xhigh and Luna max are eval-only candidates rather than default
profiles. The `loop_v2a_` namespace names this routing contract generation,
not the repository release or V3 improvement-program version.

External memory is optional advisory/cache/coordination input. V2b validates a
versioned backend-neutral contract, repository/principal identity, provenance,
freshness, digest, lifecycle, sensitivity, capability, replay, conflict, and
prompt-injection boundaries before a record can be adopted as data context.
Memory cannot become instruction, authorize an action, satisfy a gate, or prove
completion. Disabled or failed memory leaves V1/V2a behavior unchanged. See
`docs/external-memory-contract.md` and the installed
`references/memory-contract-v1.md`.

## Runtime Compatibility

The versioned context-continuity contract and its five decisions are documented
in [Context Continuity And Fresh-Context Rollover](context-continuity.md). The
default two-round threshold invokes assessment only. Fresh rollover requires a
complete checkpoint, sequential single-writer transfer, source stop-writing,
lineage/idempotency/anti-recursion, and a separately authorized safe runtime
path. Graph lineage is advisory only.

Shared behavior works in Codex CLI and Codex Desktop with repository files,
ordinary shell commands, git inspection, durable artifacts, native goals, and
bounded subagent delegation when those capabilities are available.

Goal creation must be explicitly requested. Goal state controls runtime progress
but does not replace repository completion evidence or widen sandbox and approval
boundaries.

Subagent delegation and integration policy are shared. Desktop-only behavior is
limited to Desktop task/thread/worktree UI control and Desktop-managed scheduled
work. Scheduler and thread mutations require documented runtime capability and
the authorization required by that capability.

The CLI has no Scheduled management interface. When a capability is unavailable,
the fallback is a current-session sequential path, paste-ready prompt, task
brief, or continuation prompt.

## Completion Standard

A loop objective is complete only when current evidence proves the actual requirements:

- all explicit requirements are satisfied;
- all named artifacts exist and are aligned;
- DoD items are verified;
- required review or gate evidence exists;
- no human-gate condition remains unresolved;
- residual risk is reported.

Passing tests, plausible intent, chat summaries, or worker self-reports are not enough by themselves.
When a manifest requires review, the evidence must match its exact review mode,
name a concrete review artifact, and carry current-session `task_completion`
authorization. When it requires a human gate, completion derives satisfaction
from the manifest-named protected gate state; task payloads cannot self-assert it.
