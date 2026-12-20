# 唯讀證據圖

使用者明確需要跨版本追溯時，從技能目錄執行
`python3 -B scripts/evidencectl.py graph coverage bundle.json`。需要支援 dir_fd 和
O_NOFOLLOW 的 Python。只讀取使用者指定的一般檔案，路徑不能含符號連結或上層跳轉。
不連網、不跟隨內文位置、不開啟工作者。輸入與輸出均留在核准環境。
摘要可被比對，不能當作匿名化保證。

## 查詢

用 validate 檢查結構，show 查看全圖，coverage 查看每項條件和收據，gaps 只列缺口，
stale 列出漂移收據。trace、impact、explain 在檔名後加節點 ID，trace 沿出邊追溯，explain 說明單一節點。
impact 從指定節點分別回溯入邊、沿判定相依關係查找直接與間接受影響的項目，再合併結果。
例如變更使收據失效時，會列出該收據、採用它的驗收條件及相依門檻。
不從新增列出的條件反查其他收據。查詢不改變判定，列入結果也不代表一定失效。
原生觀察沒有判定權，impact --native 只回溯原生入邊。
指定 --native 時改用 show 中的觀察摘要查原生關係。預設 JSON，--format markdown 會包成程式碼區塊。
validate 成功退出 0。其他查詢的退出 3 表示未提供條件，或條件、需求、門檻、問題仍有缺口，0 表示未見這類缺口。
輸入拒絕退出 1，用法錯誤退出 2，中斷退出 130。退出碼不授權交付。

## 建立輸入

使用 UTF-8 JSON，version 為 loop-evidence-graph/v1。以下陣列皆必填。
未知欄位、重複鍵、身分衝突、無效引用或判定循環屬結構錯誤，退出 1。
合法收據若結論矛盾會通過結構驗證，查詢時以 CONFLICT 列為缺口並退出 3。
上限為 32 MiB、64 層、10000 個本圖節點與 100000 條邊。原生文件仍受各自較低上限限制。

- nodes 每筆含 id、kind。edges 以三元陣列記錄起點、關係、終點。合法端點見
  [資料契約](../scripts/evidence_graph.py)的 RULES。depends_on 從依賴者指向前置。
  部署收據以 deployed_from 指向發行收據時，兩者的 revision 與 catalog 摘要都必須相同。
  未連接的不同版本可以並存。這條關係只供追溯，發行成功不代表部署成功。
- targets 由驗收者依獨立清單建立。每項有 id、source、binding、scope、allowed。
  binding 依 BINDINGS 列齊各維度的 SHA-256。scope 包含 domain 和已排序、不重複的 members 摘要。
  allowed 每筆綁收據 digest、role、source 和 environment。保留每次預期輸入的可信來源。
  不可從待驗收收據反推清單。
- receipts 逐項參照 target 並以 covers 連接條件。每筆提供 id、target、source、role、
  binding、scope、state、independent、environment、scan 和 waiver。無資料的 scope 用 null。
  scan 只適用掃描，分列 capability、access 與 progress。waiver 只適用 NOT_APPLICABLE，
  必須另有 policy、reason、scope 摘要。其他情況兩欄用 null。
- history 保留歷史，current 供當次比對。replacement 須以 supersedes 指向原失敗，
  並有 disposition 以 resolves 指向該失敗。decisions 記錄 id、issue、source、content。
  問題只有在唯一有效處置與所有前置條件均符合時才顯示 closed 為 true。
  expected_decisions 獨立列出 issue、source 與預期處置 digest。處置和收據皆計算完整物件摘要。
- observations 每項含 kind 與 payload。p3 提供原始 graph show JSON。git 以 repo 摘要、
  base、head、merge_base 三個 Git SHA 及 patch 摘要描述差異。
  operational 使用 documents 陣列，lineage 使用 records 陣列，projection 提供原生 manifest。
  [轉接器](../scripts/evidence_sources.py)依來源類型、快照、原生鍵及角色建立識別。
  links 每筆以 origin 摘要對應一個 node，禁止合併不同原生識別。歷史觀察時效一律 UNKNOWN。
- 本圖摘要採 Python json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
  的 UTF-8 位元組計算 SHA-256 小寫十六進位。圖節點輸出別名取 ["node", id] 的摘要。
  V2d 內部摘要仍用原生算法，不混用掃描快照、Git 物件或差異摘要。

## 解讀

MATCH 僅表示指定資料相符。分開讀原生狀態、執行結果、時效及覆蓋。
條件不完整、來源未核實、歷史結果、部分覆蓋與掃描進行中都不能證明完成。
使用者仍須核對清單、處置、身分、平台與實際受審版本。更換 head 必須重做完整合併審查。
