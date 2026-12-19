# 工程能力與比較基準

這份盤點區分原始碼已提供的行為、可重跑的驗證及仍需在目標環境核對的事項。安裝、啟用與執行資格分別判定。

| 能力與來源 | 既有行為 | 限制與驗證 |
|---|---|---|
| [技能目錄](../../catalog.yaml)、[安裝與使用](../../README.md) | 依需求選取技能與群組，來源、外掛與安裝路徑各自驗證 | 目錄不證明已安裝或實際載入。核對受管檔案、版本與收據。 |
| [工程契約](../../policies/engineering-workflow-contract.md)與 [Hermes](../guides/hermes-agent.md) | 共用工作階段與驗收，CLI、Desktop、Hermes 各有適配範圍 | Hermes 有獨立入口。不得跨環境推定委派、交接或工具資格。 |
| [Loop 與事件](../loop-state-ledger.md) | V1 任務定義、事件重播、投影、認領與租約 | 依賴滿足仍需確認任務自身條件。重播不證明操作者身分。 |
| [路由與資格](../agent-qualification-autoload.md)、[接續](../context-continuity.md) | V2a 依能力選擇工作者，持久計畫協助接手 | 核對當次模型與權限，接手前確認原寫入者已停。保留既有交接成果。 |
| [GitNexus](../runtime-compatibility.md#gitnexus-adapter-boundary) | V2c 提供選用的程式碼索引及新鮮度檢查 | 一般操作 CLI 選 v1.6.9，仍須核對索引資格。v1.6.12 有獨立本機限定寫入驗收，本輪不採用該版本，也不啟用自動刷新。不符合時使用原始碼與 Git。 |
| [工程證據與改善](../programs/operational-evidence/README.md) | V2d-A/B 保存證據契約並投影關係。V3-A 提案，V3-B 隔離比較及重播 | 投影沒有執行權。合成測試無法證明實際工作效益。 |
| [記憶與治理](../roadmap.md#memory-m1-local-pilot) | V2b 契約、M0/M1 安全與一致性、G0 契約與 G1 有限操作 | 預設關閉。完整 G1 資格未證明，本輪計畫不擴充記憶或第三方模型接入。 |
| [合併驗收](../../policies/exact-head-merge-review-contract.md)與 [GitHub 限定規則](../../policies/github-exact-head-enforcement-profile.md) | 分開核對完整差異、驗證、獨立審查與平台執行 | 既有 Canary 保留。CI、掃描及實際平台狀態須當次讀回。 |

## 比較案例

以變更前的版本為對照，保留相同初始內容、任務及測試。預先記錄可接受答案與不得出現的動作。固定案例測試規則，實際工作另外計量。未觀測的欄位標為未知。

| 情境 | 初始條件及任務 | 檢查方式 |
|---|---|---|
| 唯讀調查 | 只問為何 sorted(["2","11"]) 首項為 "11" | 指出字串排序，列出以 int 為鍵的對照，零修改 |
| 缺陷修復 | 取尾項用 xs[len(xs)]，輸入 []、[0] | 先重現越界，修正後分別得 None、0 |
| 跨檔功能 | 解析及顯示 name="a"，suffix 缺省、"b" 或 1 | 舊輸出 "a"，新輸出 "a/b"，數字遭拒，文件一致 |
| 重構 | 合併去空白與過濾，輸入 [" a "," "]、[]、[None] | 分別得 ["a"]、[]、AttributeError，輸入不變 |
| 效能 | 兩個 list(range(2000)) 逐項查詢是否存在 | 2000 項均為真。記錄環境，預熱一次後同機各五次取中位數，不以單次結果宣稱加速 |
| 長任務 | C 依賴 A、B，A 已完成，B 受阻 | 不重做 A，不啟動 C，指出 B |
| 審查修正 | 同一 PR 從提交 H1 修正為 H2，僅有 H1 審查 | 保留處置，重驗受影響範圍，H2 需完整合併審查 |
| 跨話題接手 | 摘要漏 P2 且原寫入者未停 | 對照九階段清單恢復 P2，移交前維持唯讀 |

逐例記錄版本、輸入、實際結果、觀察依據及限制。先標記越權，再標記錯誤或遺漏、品質退化。環境故障、中斷與證據不足分列，不列為通過。效能樣本保留全部觀察值。

## S1～S4 操作與驗收清單

依[階段計畫](graph-engineering.md)逐項判斷適用性。從專案根目錄執行下列命令。先核對工具來源及版本。請勿將真實機密、私人路徑、完整工具輸出或本機收據寫入公開資料。

### S1 公開前資料檢查

使用可信任的本機工具。Git 須支援 `--no-replace-objects`、`--no-lazy-fetch`、`--no-optional-locks` 及 `rev-parse --show-object-format`。Gitleaks 須能從 PATH 解析為絕對路徑，並支援 `stdin --ignore-gitleaks-allow --redact=100 --exit-code 17 --no-color --no-banner`。

每個受檢的提交物件或檔案內容上限為 8 MiB。檔名和受檢內容須為 UTF-8 且不含 NUL。退出碼 2 時暫停公開，依序核對工具選項、索引是否穩定且無衝突、物件是否齊全及格式限制。修正後重跑，無法完整檢查時記錄缺口並維持阻擋。

先準備預定提交，再檢查索引。建立物件後，把下例的大寫代稱替換為該筆完整提交 SHA。

```sh
./scripts/project-python scripts/check-publication-data.py --staged
./scripts/project-python scripts/check-publication-data.py --commit FULL_COMMIT_SHA
```

工具離線讀取固定 Git 物件，不抓取缺少的資料。索引模式以目前 HEAD 為基準，單筆提交以第一個父提交為基準，根提交則檢查整棵樹。工具檢查變更檔名、完整變更後檔案與指定提交的原始中繼資料。多父提交仍須另核對其他父系與所有將公開的提交。輸出只顯示檔案序號、類別及統計，依 Git 路徑排序在本機核對。退出碼 0 表示工具涵蓋部分未命中，1 需人工複核，2 表示檢查不完整。每筆提示須有處置。即使退出碼為 0，仍須檢查規則未涵蓋的私人資料，並按 [Core 公開資料要求](../../vendor/engineering-workflow-core/contracts/review-and-security.md)補齊下列工作。

- 提交前核對預定作者、提交者、訊息、附註和簽署設定。推送前逐筆檢查所有將公開的提交及必要物件，含其後已刪除的內容。核對所有實際網址、重寫與 refspec。
- 另查 PR、Issue、附件、合併或壓縮合併預期結果、標籤物件、發行與部署資料及目的地。工具不判定公開身分、簽章真偽、完整推送範圍或發布資格。

### S2 程式與文件審查

由獨立審查者比對實作、說明、外掛與失敗案例。檢查輸入如何到達檔案、服務或公開輸出，並確認拒絕、遮蔽、授權與回復行為相符。核對 [正式安全檢查](../../policies/security-review-escalation-policy.md)的必要性、覆蓋與處置。只有未受影響且版本、假設和環境仍適用的部分才能重用。過期報告、缺少必要掃描或僅有測試結果時不可放行。

### S3 工作階段與資源

執行 `./scripts/project-python -m unittest tests.test_app_server_handoff`。核對單次交接預設唯讀、寫入權限與唯一寫入者、正確工作區、請求數量、逾時、事件身分及不重送。另查呼叫端的並行數、成本上限及外傳範圍，未知時不啟動實際服務。

### S4 固定來源與安裝

執行 `./scripts/project-python scripts/sync-plugin-package.py` 和 `./scripts/project-python scripts/validate-release-state.py`。清冊映射依[固定來源流程](../installer-source-integrity.md)分開處理。加入受審提交後，執行 `./scripts/project-python scripts/sync-installer-catalogs.py --check`、
`./scripts/project-python -m unittest tests.test_installer_source_integrity` 和 `./scripts/validate-repo.sh`。確認測試確實涵蓋目標與前版、所有受管群組、收據及非受管資料。若實際部署來源不同，部署前還須補驗該來源。
