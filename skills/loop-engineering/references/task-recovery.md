# 離線重排與恢復

Read this only for an explicit offline recovery comparison.

只在明確要求比較恢復決策時使用。先依[任務協調](task-coordination.md)準備已核實的當前情境，保留 P3 來源、P4 證據及 P5 的時鐘、資源與授權限制。CLI 與 Desktop 都需要本機可執行腳本。缺少必要證據就停下相依工作，不能把離線建議當成派工或重送許可。

## 執行前

核實同一專案和目標的前次輸出、來源版本、工作範圍、事件順序及全部在途嘗試。另核對截至觀測時的事件全集、每筆收據、主體、授權、目標、有效期、目前政策及外部結果。讀回外部結果本身也要有授權。若觀測後有變動，先更新情境。不要從待驗檔案自行產生信任依據。程式只能比對輸入的一致性。

在目標 Git 根目錄使用已核實的腳本與摘要。各檔放在同一儲存庫內，採用不含個資的本機測試資料，避免納入提交。保持帳本所綁定的工作樹狀態。

```sh
python3 -B "$LOOPCTL" recover ledger.yaml --repo-root . \
  --snapshot scenario.json --snapshot-sha256 "$SNAPSHOT_SHA256" \
  --protected-history-sha256 "$HISTORY_SHA256" \
  --recovery recovery.json --recovery-sha256 "$RECOVERY_SHA256" \
  --events-sha256 "$EVENTS_SHA256"
```

## 恢復檔

沿用快照的 UTF-8 JSON、4 MiB 上限及安全代號規則。兩個檔案的 SHA-256 均針對原始位元組。下文的結構摘要採 Python `json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)` 的 UTF-8 SHA-256。摘要用小寫十六進位。所有欄位必填。

| 欄位 | 內容 |
|---|---|
| version | `loop-recovery/v2`。舊版缺原角色，不能直接改版號續接。須從原始紀錄重新核實及重建 |
| snapshot | 當前 P5 快照的結構摘要 |
| before | 首次用 null，續接使用已獨立核實的前次 `recovery.checkpoint` 全文。確認為同一條歷史且沒有漏掉末筆事件 |
| events | 從起點起按序排列，含重複最多 10,000 筆。外部核實的 EVENTS_SHA256 是依首次出現順序，對每筆唯一事件的結構摘要組成的陣列再取結構摘要，空歷史亦須核實 |
| deadlines | P4 每個 target 的代號對應 UTC 整秒到期時間，確認無單獨期限才用 null。到期即失效，沿證據相依傳播。快照本身仍須有效 |
| original_roles | 每個 done 或 accepted 任務代號對應原始成果紀錄中獨立核實的角色 reader、writer 或 reviewer。無結案成果時用空物件。不可由當前角色推定。缺漏、多列或與上次仍結案的原角色矛盾時拒收。重開或移除後再次結案須重新核實原始紀錄 |
| pending | 任務代號對應已核實的當前待辦操作鍵。僅用於同一任務已有嘗試紀錄且能識別唯一待辦的操作鍵。首次嘗試不可填入新鍵，須另列獨立任務，重新核對依賴及授權。沒有待恢復的操作時用空物件。缺鍵時已成功操作仍阻止整項重做。多個待辦無法區分時停止並先拆分任務 |

事件含 `id sequence at task kind data`。序號從 1 連續遞增，時間採快照的 UTC 整秒格式，不能倒退或晚於觀測。相同 ID 同內容只計一次。所有代號限英文字母開頭，後接英數、底線或連字號，共 1～64 字元。收據使用獨立核實、逐事件不同的 SHA-256。

- `attempt` 的 data 含 operation 代號、destination、subject、target、intent、content 五個身分及內容摘要，以及 members。成員為排序且不重複的 1～128 個代號。相同操作不得換鍵或跨任務重送。
- `readback` 沿用同一組欄位，另含原嘗試的事件 ID attempt、receipt、outcome 和 completed。success 列出所有成員，partial 列出累積完成的非空真子集。unknown 傳空陣列並保留之前已確認部分，absent 僅於確認全未生效時傳空陣列。只有 absent 可重新評估相同操作，仍須核對現行授權。
- 寫入者失聯、逾時或中斷時，`lost`、`timeout` 或 `interrupted` 帶 owner、receipt、原 paths 及 locks，路徑與鎖各最多 32 項。保留新舊占用聯集，在途槽位須含此工作，不能在 external 再重計。範圍不明時保守視為衝突。
- 依序用 `stopped`、`observed`、`handoff` 核對原寫入者停寫、現況與唯一接手者。各帶同一 owner 和各自 receipt，最後一筆另帶不同的 successor。交接事件不解除現有帳本占用或取得寫入權。交接完成後，若任務已移除，或沒有現任 owner 且不在 in_progress、reviewing 狀態，歷史交接不再要求當前角色為 writer。以同代號重新加入的 ready 任務可依當前條件重新評估。重新結案時須依新成果核實原角色，持續結案的同一成果仍不得更換原角色。未完成交接或仍有占用時，繼續核實寫入者及現任 owner。任務移除不會清除交接與操作紀錄。

## 判讀

對 done 或 accepted 任務，依原成果及可核實的紀錄重驗角色與資格（qualified）、必要的審查獨立性（independent）及唯讀條件（read_only）。當前角色不同時列出 original-role，不能靠再次交接消除。資格不符、無法確認或角色不一致時列入 invalidated，後繼不能沿用該成果。permission 和 available 表示新派工的現行授權與可用性，單獨變動不撤銷既有成果。原授權及成果有效性仍須由必要證據支持。

逐項比對清冊中的完整任務定義，包括 dod、verification 及優先序。即使選取結果相同，定義有變的任務也列入 affected，並重算該任務及新舊圖的後繼。遇到日期等無法用 JSON 無損表示的 YAML 任務欄位，該任務改用整份清冊摘要比對。完成條件變更後須重新核實原證據能否支持新要求，無法確認時不得沿用通過紀錄。定義摘要只能辨識變動，不能證明證據有效。

tasks 中的 pending_operation 指出已核實的待辦操作鍵，沒有指定時省略。切換或移除該鍵會改變決策摘要，列入 affected，即使相依判定可以沿用。

成功回傳 JSON 或 Markdown。先查 `recovery.readback`、`completed`、`workers` 及 `invalidated`，再核對 tasks 的狀態與原因。操作已成功仍需任務結案與有效證據才能滿足後繼。資料衝突、歷史缺口或範圍無法對應時，結束碼 2 表示拒收，先核實來源再試。

`recomputed` 與 `dependency_reused` 只計當前圖的前置完成判定。前次圖重建、事件、證據及資源競爭仍全域核對。以 `baseline_nodes` 與 `global_nodes` 分列規模。`affected` 與 `retained` 比較最終任務決策，包含容量遞補影響。`mode` 和 `reasons` 說明重算方式。程式不連線、不派工、不改帳本，不能證明真實服務資格、並行安全或授權。
