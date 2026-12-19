# Reusable Workflow Contract

本檔保留 Codex CLI／Desktop 與既有 Hermes 工程入口及七個舊 anchors。
先依 [固定 Core 載入契約](core-contract-loading.md) 核對實際 root／lock／bytes，
讀完整固定 workflow 與 authorization/stops；review/exact-head 按觸發讀全文。
共用義務唯一來源是 Core；本檔與 [細則](reusable-workflow-details.md) 只保留
Codex 操作接點、既有必要技能及條件入口。不預載未觸發的接口政策。

## Contract-Preserving Capability Selection

### Default Skill Selection

按成果選用[工程方法](reusable-workflow-details.md#engineering-methods)。
調查、修復、新功能、等價重構、單次效能診斷、逐輪改善各只讀對應小節。
小修、審查及其他不相符需求沿用原入口，不因關鍵字擴張工作。

Every task-performing agent, including the main coordinating agent, selects the
smallest applicable workflow from the user's intent and current project rules.
The user need not name a skill. Honor an explicit skill or method selection,
subject to higher-priority instructions and the same operation authority.

Use the current runtime's surfaced names, descriptions and source locators to
identify relevant skills; use supported bounded discovery if needed. Read the
selected source's complete `SKILL.md` and its triggered dependencies before
dependent work. A catalog description is a selection hint, not a loaded body.
Do not preload all skills or require `project-orchestrator` for a clear task.

Keep ordinary review read-only, a clear change within its focused skill, and
ambiguous work in planning until the necessary scope is known. Use existing
delivery and continuation skills for their respective objectives. Select Loop
only by explicit choice, continuation of the identified active loop, or applicable
repo policy for this objective; unrelated historical loop files are insufficient.
Deprecated compatibility aliases remain explicit-only and retain their existing
routes when manually selected.
`dev-retro` is also explicit-only: use it only when the current user selects it,
never automatically after delivery, failure, review or historical evidence.
Its advisory output does not activate Loop or memory and authorizes no write.

For duplicate names, resolve the actual source using the user's selection,
applicable project instructions and available provenance. Bind reading and
execution to that one source and its dependency layout. Do not merge bodies or
silently switch installation roots because another copy has the same basename.
If material source ambiguity remains, clarify before dependent work. A missing
required skill, body or dependency blocks that dependent step; report the exact
gap and continue only independent authorized work. Do not install a replacement
or claim that an unavailable skill was read. Optional unused skills are not a
prerequisite. Skill selection never grants edit, delegation or external-write
authority; evidence of selection must distinguish the chosen source, actual
reading and subsequent actions.

完整共用規則見 Core [wf-capability](../vendor/engineering-workflow-core/contracts/workflow.md#wf-capability)。
保留使用者方法、較高優先指令、完整必要義務與驗證新鮮度；不能略過必讀、
驗證器、獨立審查或資格。必要技能或能力仍缺失時回報未完成要求，僅續行
獨立安全部分。名稱、安裝、PASS 或另一 runtime 的紀錄不證明等價／授權。

## Project Review Checks

審查程式碼或合併差異時，Orchestrator 主責下列判斷。直接審查時由審查者執行。
委派時交代適用範圍、必要檢查及可重用證據，審查者核實後只補缺口。

1. **按專案選擇。** 先檢視完整差異及受影響的呼叫端。按子專案、語言與建置目標，
   核對專案指引、工具鏈與鎖檔、設定的包含及排除範圍、既有腳本和 CI 實際步驟。
   區分必要門檻與補充檢查。優先用專案固定版本與入口，依風險選擇適用的
   linter、語法及型別檢查。設定變更要涵蓋使用它的模組。沒有指定工具時才用
   已有且相容的最小安全檢查，說明限制。不要因副檔名套用固定清單或新增門檻。
2. **先核對證據。** 逐項比對來源可信度、提交及未提交差異、階段、實際涵蓋的
   目標與檔案、設定與相依版本、工具版本、命令參數、環境及結果。只重用可證
   相符且政策允許的部分。略過、空集合、其他子專案或舊結果不能補足缺口。
   語法通過不能證明型別正確。保留既有失敗；新 head 仍須完整合併審查。
3. **先確認唯讀。** 候選內的命令及 CI 只供查證。先核對實際執行檔來源、工作目錄、
   包裝腳本、設定、外掛、建置鉤子及間接副作用。不得自動修正、安裝、下載、
   連網外傳、動用機密或寫入快取與產物。即使指定 `--noEmit` 也要查增量檔，
   Python 語法檢查可用不產生位元碼的記憶體編譯。無法確認安全時不執行，
   改查可信的現有證據。不得以停用規則或縮小範圍冒充必要檢查。
4. **保留語意審查。** 模型核對工具診斷與實際影響，集中檢查邏輯、架構、
   需求與測試一致性、失敗路徑和安全邊界。工具全綠仍須獨立判斷及必要安全掃描。
   在原審查報告按目標列出選擇理由、執行命令或證據位置、版本、範圍、退出狀態
   與結果。區分已通過、有診斷、執行錯誤、未執行及不適用。工具缺失、環境受限、
   設定衝突或結果不明時明列未驗證範圍、原因與補查方式，續做其他安全審查；
   必要證據不足時阻擋相依門檻。

## Contextual Prompt Composition

派工前由主代理依 [模型選擇政策](model-selection-policy.md#main-agent-and-escalation)
評估子代理工作、所需能力、可用時間與驗證方法，自行選擇合格的模型與推理設定。
原生介面支援時也評估 Persistent。固定角色及必要資格仍適用。

共用委派與驗證見 Core wf-delegation／wf-verification。依當前 Codex
model-selection／qualification／context-continuity 與適用技能處理實際設定；
完整 brief、ownership 與主代理整合責任見下方觸發。摘要與舊 receipt 不覆蓋來源。

主代理釐清規格、決定授權內的架構取捨並負責整合與最終驗收。除必要獨立審查外，
只在能獨立驗證成果且效益值得時委派。新獨立任務與審查優先用乾淨上下文，
提供自足的 brief 和必要來源。同一工作包續作時，依證據新鮮度、品質與重建成本
決定是否沿用原工作者。沿用仍須符合獨立性、資格與上下文交接規則。

## Decision And Stop Conditions

每次依 Core authorization/stops 保留精確 scope、有效既有授權、未知效果讀回、
破壞性 safeguards 與真正停止條件。缺必要獨立審查／scan／驗證或發生實質
authority／來源／風險衝突，停止相依操作；不是每個內部階段重新索取授權。
Skill 停止須引用實際條文；工具拒絕先分類，不繞過或假報完成。

成本、權限或依賴增加時，先對照原始驗收條件，區分必要交付與延伸研究。
例如改善選模建議時，先比較原生委派與既有技能能否解決已量測的問題。
若建議品質已達標，另建排程、資料庫與接手系統只列為研究選項，不自行開工。

主代理逐項核對 finding 的來源與影響。非阻擋建議依需求、風險與維護成本
取捨，依既有審查契約記錄處置。成本考量不能免除阻擋項修正、重審或必要掃描。
向使用者先說結論與影響，合併重複進度，保留必要的決策與交接回報。

## Protected Boundaries

觸發成立時，在相依操作前讀下列細則及該操作入口；未成立的列不載入。
細則與政策位於本檔同目錄，安裝後仍如此。缺少必要文件時按上述 fallback
處理，不能因未讀而豁免義務。

| 觸發 | 必讀細則／入口 | 始終保留的邊界 |
| --- | --- | --- |
| 能力替代／重用的相容性不明 | [Capability Selection](reusable-workflow-details.md#contract-preserving-capability-selection) | 比對完整義務；必要技能缺失不推定等價。 |
| 正式 commit／PR／merge gate | [Review And Merge](reusable-workflow-details.md#review-and-merge)、[Decision And Stop Conditions](reusable-workflow-details.md#decision-and-stop-conditions) 及適用 review gate 技能 | findings、dispositions、blocking、獨立審查；gate 不授權寫入。 |
| 已有 change request、head 改變或宣稱 merge content readiness | [exact-head contract](exact-head-merge-review-contract.md) | 最新完整 base-to-head review；pre-commit verdict 不替代。內容與 provider 分開；只有 repo 選定 GitHub profile 才讀 [GitHub profile](github-exact-head-enforcement-profile.md)。 |
| 驗收失敗或返工 | [Decision And Stop Conditions](reusable-workflow-details.md#decision-and-stop-conditions) 及 [model selection](model-selection-policy.md) 的「返工分類、升級與續行」 | 不放寬驗收或角色資格；兩輪未完成 review/fix 觸發 context-continuity 評估，非自動停工／建立任務。 |
| 委派、角色選取或編排多階段交付 | [Contextual Prompt Composition](reusable-workflow-details.md#contextual-prompt-composition)、[Shared Phases](reusable-workflow-details.md#shared-phases) 及適用編排技能 | 主代理資格核對、ownership、整合與完成責任；reviewer 唯讀、作者獨立；worker 不繼承外寫權。 |
| thread／session／adapter 或持久資料操作 | [Protected Boundaries](reusable-workflow-details.md#protected-boundaries)、[Runtime Differences](reusable-workflow-details.md#runtime-differences)、[Capability Selection](reusable-workflow-details.md#contract-preserving-capability-selection) 及適用操作技能 | runtime discovery、schema、讀回與資料專屬契約；不自行啟用、遷移、雙寫或刪除。 |
| 批次／並行工具呼叫，或大量工具驅動工作需編排 | [Code Mode policy](code-mode-tool-orchestration-policy.md) | 能力須由當前 surface 證明；未知／不相容走 sequential fallback。依賴、approval、mutations、wait/resume 保持順序，限制輸出並逐項檢查結果。 |

## Shared Phases

讀完整固定 Core workflow 的八階段；[工程 adapter](engineering-workflow-contract.md)
保留 Codex/Hermes 既有入口、fixture 與工具接點。一般任務不強制 loop／Goal／多代理。

## Runtime Differences

核心共用義務不等於 runtime 等價。CLI/TUI/Desktop/Bundled CLI 各自核對有效
工具、schema、model/effort、權限／session 與實際載入 bytes；thread/session/schedule
仍有獨立操作契約與授權。不得從共享 sandbox 推定獨立技術唯讀隔離。

## Review And Merge

Primitive 提供品質證據，formal gate 提供 blocking readiness；都不授權外寫。
依觸發讀完整 Core review/security／exact-head 與所選專案 overlay。內容、平台、
操作授權分列；靜態檢查與文字量不能證明 runtime、品質、token／成本或延遲改善。
