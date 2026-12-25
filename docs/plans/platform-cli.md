# P9 共用唯讀 CLI 契約

依 [P8 決策](platform-capabilities.md#本期採納決策)，Codex Desktop 與 Antigravity App 先共用同一份工程判定。第一批固定既有 [loopctl.py](../../skills/loop-engineering/scripts/loopctl.py) 的讀取行為和[離線測試](../../tests/test_platform_cli_contract.py)。平台入口與安裝驗收分批進行。此文件不宣布任何平台已正式支援。 各介面的已驗用途與限制見 [P10 雙端驗收](platform-acceptance.md)。

## 從使用者請求到判定

平台先核對授權、工作區、技能和工具唯一來源、固定程式版本及實際輸入。來源衝突、同名多份生效、必要版本或權限不明時，停止相依操作。不得自行清理副本、讀取另一端設定或切換到未驗證的執行器。

平台在呼叫前與採用結果前，須從核准的發行清冊或固定來源核對 CLI 提交及檔案摘要，並從當次工作區與有效政策獨立確認儲存庫、候選提交、完整差異（含未提交內容）與政策版本。依已約定的摘要算法核對快照的 `repo`、`diff`、`policy`。缺少可比的可信預期值時，停止相依判定。

圖的 `head` 是帳本記載的來源提交。[來源檢查](../../skills/loop-engineering/scripts/loopctl.py)可能接受符合條件的祖先提交。比較與恢復命令核對快照、帳本和證據間的一致性，不能證明快照對應目前候選。平台若要呈現當前候選的建議，須另核對帳本與快照的來源提交等於該候選，並確認以上條件未變。歷史結果只供查閱。

在來源庫用 `./scripts/project-python -B skills/loop-engineering/scripts/loopctl.py`。下表列出子命令，均指定 `--repo-root` 指向已核對的 Git 根目錄，使用 JSON。此範圍只讀第二版帳本。平台應同時檢查退出碼、輸出結構與來源綁定，不能只解析畫面文字。

| 目的 | 輸入 | 成功時核對 |
|---|---|---|
| 稽核 | `audit LEDGER` | `status=valid`、空的 `errors`、事件數與受保護歷史摘要。即使通過，`protected_history_origin_authenticated` 仍為假。 |
| 查圖 | `graph show LEDGER`、`graph ready LEDGER`、`graph blocked LEDGER` 或 `graph explain LEDGER TASK` | 核對 `objective`、`head`、`sequence`、`query`、`task`、`ledger_sha256`、`manifest_sha256` 和對應的 `result`。圖上的就緒狀態不能代替當次權限檢查。 |
| 比較任務 | `coordinate LEDGER` 加快照及歷史參數 | `version=loop-coordination/v1`，核對 `snapshot`、`selected` 和各任務的 `state`、`reasons`。退出 0 仍可能因 `permission` 排除個別任務。 |
| 恢復預覽 | `recover LEDGER` 加相同參數與恢復資料 | `version=loop-recovery/v2`，另核對 按操作列出已完成項的 `recovery.completed`、待讀回操作清單 `recovery.readback`、過期證據目標識別碼的摘要清單 `recovery.expired` 和按任務列出的失效資訊 `recovery.invalidated`。已完成項不得重送。結果未知或部分完成時，依原請求和當次嘗試讀回。 |

`audit` 和 `graph` 的現有成功輸出沒有獨立的版本欄位。先綁定已驗 CLI 版本與對應欄位，不虛構版本。圖與兩個建議命令都要求 `advisory_only=true`、`authorization_granted=false`、`parallel_safe=false`。後兩者另要求 `runtime_verified=false`。選中只表示可供評估，不能執行、寫入或變更工作所有權。

### 中斷後的恢復預覽

重開工作區後，主責依[任務恢復契約](task-recovery.md)核對原任務、操作與嘗試，確認目前候選、清冊、授權和唯一寫入者。無法唯一對應時停止。以符合下節路徑限制的帳本、快照和恢復資料呼叫 `recover`，讀回後再核對來源與授權是否仍有效。

例如，一個操作包含 A 和 B，若只有 A 的完成收據，先依可信來源核對收據對應的操作、嘗試與成員，確認後才採計 A。依 `recovery.readback` 回查原操作前，另核對當前讀取授權。B 的結果不明時不重送。即使任務已取消，仍須釐清在途效果。其他任務獲選只供主責評估。CLI 只重播所提供的事件，無法自行尋找任務票、向外部查詢結果或接管工作。

### 自動讀回的採納決定

[P10 隔離中斷測試](platform-acceptance.md#隔離中斷與恢復)顯示，指定入口可省去再次提供任務編號和結果的步驟。但測試程式只處理已知目錄的一張票。它自行產生的收據與退出紀錄不足以證實外部操作結果或原寫入者已停寫。本輪保留現有 CLI，不併入測試程式。

若兩端反覆需要人工整理輸入，優先評估共用的本機唯讀輸入整理功能，沿用 `recover` 判定。以相同任務比較人工步驟、錯配率與維護成本。兩端都要驗證多票歧義、收據未寫完、版本漂移、授權撤回及寫入者衝突時能停止相依工作，且部分完成與重複事件不造成重送。平台喚醒及外部查詢另行評估。

### 輸入路徑與圖查詢

呼叫前先核對每個輸入路徑的讀取授權，包含帳本引用的規格和清冊。`audit` 在檢查 Git 來源前就讀取帳本，不可用它試探路徑是否獲准。

`graph`、`coordinate`、`recover` 使用已核對的實體庫根目錄。帳本、規格、清冊及命令所需的快照與恢復資料都須在該庫內。從庫根目錄到檔案不得經過符號連結，每個檔案必須是連結數為一的一般檔案，大小不超過 4 MiB。庫外暫存檔即使摘要相符也不能直接使用。缺少合規輸入時停止，不自行搬移資料。

圖查詢的 `result` 依命令而異。`show` 以任務識別碼對應任務物件，`explain` 回傳指定任務的物件。`ready` 列出就緒任務識別碼，`blocked` 以受阻且未結束的任務識別碼對應原因清單。

### 證據與失敗處理

- 比較與恢復都要提供 `--snapshot`、`--snapshot-sha256`、`--protected-history-sha256`。恢復另需 `--recovery`、`--recovery-sha256` 和 `--events-sha256`。檔案摘要核對原始位元組，輸出 `snapshot` 是解碼後資料的規範化摘要，兩者不可互換。歷史與事件摘要依[任務協調](task-coordination.md)與[恢復規則](task-recovery.md)獨立核實。沒有受保護歷史才用 `none`，不得從待驗資料自行建立信任。
- 帳本、規格、清冊、快照、事件或候選有漂移時，停用舊判定，核對原件與影響範圍。證據過期或失效時保留其拒絕理由，不能用先前通過結果補足。人工暫停優先於任何可選任務。
- 稽核語意不符可回傳 1 和 `invalid`，來源錯誤可回傳 2 和 `error`。圖、比較與恢復拒收時可回傳 2 和 `invalid`。所有非零退出、逾時、不可解析、缺必要欄位、未知版本或前後矛盾都停止相依工作。只回報可證實的原因，不自動重試或從相同錯誤推測根因。

## 驗收順序

1. 執行 `./scripts/project-python -B -m unittest tests.test_platform_cli_contract`。測試以合成 Git 來源呼叫命令入口，核對 JSON、拒絕理由及執行前後的檔案內容。這不驗實機技能路由。
2. P9 先分端驗最小介面，對同一輸入比對實際 CLI 版本、判定與呼叫次數。缺來源證據、誤路由或重複執行就停止該端放行。平台只轉換輸入與呈現結果，不複製核心規則。
3. P9 在另有安裝授權的隔離環境分端試驗安裝、升級、回退與再升級。P10 再依[共存與版本驗收](platform-capabilities.md#技能來源與共存驗收)驗乾淨單裝、共存、更新、移除及回退，核對另一端及非受管資料不受影響。P10 分開驗明確選取與自動觸發，不支援的方式記錄依據與限制。
