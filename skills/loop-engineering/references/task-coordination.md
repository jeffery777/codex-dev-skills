# 唯讀任務協調

Read this only for an explicit offline coordination comparison.
使用者要求比較編排決策時才查詢。指令不呼叫服務、不認領、不派工、不改帳本，也不證明任何人可以執行。CLI 和 Desktop 均須有可執行此指令的環境，缺少環境就保留原流程。

## 使用前

先用 P3 核對當前 Git、帳本與任務清單。由操作者另行確認工作範圍、受保護事件及授權收據、當前角色資格、獨立性、唯讀限制、占用和預算。逐項確認 P4 的必要條件、版本與來源。保存這份核實過的快照的原始位元組 SHA-256 和受保護歷史摘要。不得用待驗資料自我背書。未能確認先停止，無受保護事件時才明確傳入 none。

從目標 Git 根目錄執行，LOOPCTL 指向已核實的技能腳本。環境變數由操作者提供。

```sh
python3 -B "$LOOPCTL" coordinate ledger.yaml --repo-root . \
  --snapshot scenario.json --snapshot-sha256 "$SNAPSHOT_SHA256" \
  --protected-history-sha256 "$HISTORY_SHA256" --format json
```

## 快照

使用 UTF-8 JSON，單檔最多 4 MiB。內嵌 P4 原生文件仍各限 128 KiB。只用去識別代號。下列欄位均必填。所有摘要均為小寫十六進位。輸入快照為離線假設，程式不核實外部來源是否真實。

- version 固定為 `loop-coordination/v1`。head 取 P3 show 的 head，ledger 和 manifest 分別取 ledger_sha256 和 manifest_sha256。repo、diff、policy 為操作者確認的儲存庫、差異和政策 SHA-256，涵蓋精確操作範圍。即使沒有相關 P4 綁定也要由操作者核對。observed 和 expires 為 UTC 整秒，格式如 `2026-01-01T00:00:00Z`。效期取所有輸入有效區間的交集，到期瞬間不再有效。來源 updated_at 與所有事件 occurred_at 均須在 observed 當下或之前。
- receipts 按事件順序列每筆受保護操作的 event_hash、action、authorization_receipt_sha256。依既有 Loop 契約計算。無事件用空陣列。歷史收據不能轉為當前授權。
- evidence 使用完整 P4 `loop-evidence-graph/v1`。各目標 binding 中的 head 或 revision 使用 P4 digest 對 head 字串計算，即 SHA-256 的輸入包含 JSON 雙引號。repo、diff、policy 如有必須一致。不得改寫其他版本的證據來配合本情境。
- slots 和 budget 依序代表並行槽位與同單位成本。各用四個非負整數組成的陣列，順序為總額、已用、在途、另行預留。後三項互斥。總額不得超過已核准限制。未知用 null。任一剩餘額為零即不入選。
- external 是帳本之外所有在途工作的陣列，最多 256 筆。每筆必填 role（reader、reviewer 或 writer）、paths（最多 32 條相對路徑，每條最多 1,024 字元）及 locks（最多 32 個鎖代號）。路徑與鎖的格式同下方任務規格。無外部占用用空陣列，未知用 null。在途槽位須等於帳本內活動或未釋放的任務數加外部工作數。每工作一槽。
- tasks 以所有任務 ID 為鍵，最多 256 項。ID 與鎖代號用英文字母開頭，限 ASCII 英數、底線或連字號，最多 64 字元。每項格式如下。

```json
{"role":"reader","permission":true,"qualified":true,"available":true,
 "independent":null,"read_only":true,"aliases":true,"locks":[],"cost":1,"required":[]}
```

role 可用 reader、reviewer、writer。六個布林值依序表示作業許可、既有路由與資格核實、可用、評審獨立、技術唯讀、已排除未列路徑別名。未知用 null。任務清單的 kind 為 review 時只接受 reviewer。一般實作後需要審查並不改變本步角色。兩種查讀角色都需要技術唯讀，評審另須獨立。寫入角色須明確核對 read_only 為 false，為 true 時阻擋，未知時不入選。讀寫相交或同一寫入者限制會阻擋並行。每項最多 32 個鎖、32 個範圍與預期路徑合計。路徑限相對路徑，以 / 分隔非空片段。每段只接受 ASCII 英數、底線、連字號和句點，不能是 `.` 或 `..`。目錄相交及大小寫別名視為衝突。清單為空或任一路徑不符合此格式時，整組路徑視為未知，保守判定與所有其他工作相交。外部工作有此情況時會阻擋候選任務，並在 occupied 列出該工作。cost 是新增成本，數值上限同各項預算為十億。required 是本步到期的 P4 criterion ID 清單，最多 128 項，代號格式同任務 ID，不得重複。重複時整次查詢退出 2。未知用 null，空陣列代表無前置佐證，結案前置仍須提供佐證。

## 讀取結果

成功結果的 version 固定為 `loop-coordination/v1`，適用於 JSON 及 Markdown 內的 JSON。重播前先核對版本與 snapshot 摘要。版本缺漏或不符時，不得當作此版本的結果。

輸入與輸出各有獨立上限。完整 JSON 結果最多 8 MiB（8,388,608 位元組），以 ASCII 跳脫、兩格縮排的 JSON 計算，不含結尾換行或 Markdown 標題與圍欄。各項輸入都在個別上限內，仍可能因多個任務重複展開條件、占用或前置清單而超出結果上限。超限時整次查詢失效，不提供部分建議。請保留完整的相依與占用資料，避免將分批結果視為同一輪可並行的建議。

退出 2 表示輸入、版本、來源、時效或結果大小不符。退出 0 只表示查詢成功。Markdown 可用 `--format markdown`，內含相同 JSON。snapshot 為 P4 digest 的標準化內容摘要，與命令列原始位元組摘要分開。next_checks 按條件列出第一個有缺口的直接上游節點摘要。以 P4 digest 計算 `["node", 節點代號]`，在同一快照比對並追查該節點。null 可能表示條件已符合，或沒有可指向的直接上游缺口，請搭配 criteria 判讀。先查每項的 reasons、unmet 直接前置、criteria 佐證缺口、occupied 既有占用、competing 同輪競爭與 before、after 的剩餘槽位和成本。依 ID 順序只選取截止點已就緒的項目。closed、active、blocked、unknown、defer 都不入選。selected 只供比較，runtime_verified、authorization_granted 和 parallel_safe 均為 false。若狀態變動，先重建並重新核實快照。
