# Issue #405：v0.41.1 維護修補候選

## 目標與已核對來源

為維護者準備 v0.41.1 patch 候選，保留既有 CLI／Desktop 共享分層、
Core v0.5.0 的完整 31 檔、執行權限及完成標準。本計畫記錄候選製作，
不表示版本已發布、已安裝或任意 runtime 已取得相容資格。

2026-12-07 查讀的 main 起點為
`e9ce8ebc487fcaa1880f391533e67960dd631bda`。已發布基準 v0.41.0 的
annotated tag object 為 `638925188243b73476a44bffde2392068639354b`，
dereferenced commit 為 `cdef5f5c687b8357fab28b86af56a786d6b6fd2e`；
GitHub Release 442471327 指向相同 commit，非 draft、非 prerelease。
這是當次查證結果，後續發布前仍須重新讀回。

[Issue #405](https://github.com/jeffery777/codex-dev-skills/issues/405)
已建立並讀回，遠端 `codex/issue-405-release-v0411` 從上述 main 起點建立；
遠端 ref 與本機 HEAD／upstream 核對後才開始本文件。沿用 local checkout，
由主代理單一寫入；既有 Issue #385 未追蹤檔案不納入、不改寫。

## 範圍與需求追溯

基準 tag 至來源起點的完整差異為 14 commits／24 files，包含：

| 來源 | 納入的既有修補 | 必須保留的條件與驗證 |
| --- | --- | --- |
| #397／#398 | controller 改為事件觸發，合併排隊事件後重查當前狀態 | 原始事件仍作資料，privileged collector 不執行 PR 程式；相關 controller／workflow 測試 |
| #399／#400 | worktree attachment 與 cwd 指引 | 區分當前回合返回位置及後續回合 cwd；原生接口文件測試 |
| #401／#402 | Desktop 公開接口欄位、來源與雲端目標指引、固定來源映射 | CLI executor 與共享契約不變；來源／plugin 一致、安裝來源與往返驗證 |
| #403／#404 | 固定 ubuntu-24.04 runner 以配合 Python 3.12.9 | 既有 CI 政策與安全設定不變；實際候選 head 的 hosted CI |
| 本次明確授權 | 0.41.1 候選、必要驗證、獨立審查與 Security Diff Scan | 實際 tag 與 Release（包含 draft）仍待使用者最後確認 |

這些變更修正既有操作與維護行為，沒有新增技能或擴大 runtime 公開能力，
因此使用 patch。此次不修改 Core、CLI executor、installer 執行邏輯、
Actions 政策、ruleset、排程或使用者安裝，也不順手處理 Issue #385。

## 最小製作切片與不可變來源

先取得適用的獨立深入設計／安全分析，再修改版本與封裝。獨立 reviewer
不得由作者自審替代；既有僅限 #402 的環境例外不能推定適用於 #405。

1. **Payload A**：同步 `catalog.yaml`、`install.sh` 與 plugin manifest 為
   `0.41.1`，建立 `docs/releases/v0.41.1-split.md`，更新 changelog、README
   準備紀錄連結及必要測試。既有 roadmap 已描述穩定的 release-state 分層，
   無實質缺口就保留，不為換版本而修改。generated plugin 僅在同步檢查要求時更新。
2. 固定並審查 A 的實際內容，完成該階段必要驗證與掃描，才作真實 payload
   commit。新 catalog 尚未註冊時，A 明列為尚未 install-ready；不得將
   這項已知相依缺口記成完整安裝驗證通過。
3. **Mapping B**：只以真實、已審 A 的 commit SHA 追加第 22 筆
   `installer/source-catalogs.json`，同步 generator 的 revision 清單及
   `docs/installer-source-integrity.md` 點時紀錄。前 21 筆來源完整保留。
   不登錄 placeholder 或 synthetic revision；不在 B 偷改 A 的受管 payload。
4. 加入兩個已註冊 0.41.0 來源至 0.41.1 的往返及代表性失敗回復驗證，
   完成整體候選檢查、審查及必要重掃，才提交 B、push 並建立 Draft PR。

驗證若需要可 clone 的完整 A+B tree，可建立僅限本機的驗證 snapshot；
它不作正式來源映射、不推送、不取代真實 A。每次 mutation 的前置檢查
必須失敗即停，不能讓 assertion 失敗後仍執行 commit。公開 commit 使用
GitHub noreply 身分，不帶入個人信箱或本機紀錄。

## 驗證與完成判準

各驗證 checkout 使用自己的 `scripts/project-python` 選取固定 Python
3.12.9，先印出 interpreter 並驗證 PyYAML；不複製 `.venv`、不改用 system
Python。使用乾淨、短路徑驗證副本，保留原 checkout 的 ignored cache 與使用者資料。

- `./scripts/project-python -B scripts/validate-release-state.py`：source／package
  版本一致，候選結構合格；普通驗證保持離線，不推定 GitHub 發布。
- `./scripts/project-python -B scripts/sync-plugin-package.py` 與
  `./scripts/project-python -B scripts/sync-installer-catalogs.py --check`：按各腳本的
  check 契約核對封裝與真實來源；寫入模式僅用於明確的生成切片。
- 完整既有 release-state／runtime 文件檢查，加上新候選版本與範圍測試；
  歷史 release notes 與凍結歷史測試不因新版本改寫。
- 安裝往返涵蓋全部 managed groups、profiles 保留及明確選用、非受管資料、
  receipt、檔案 bytes／modes／inventory、Core 31 檔及代表性 receipt 失敗回復。
  保留既有來源與 fault 測試，檢查前 21 筆未變及第 22 筆確為實際 A。
- 適用完整單元測試與 `./scripts/validate-repo.sh --skip-unit-tests`，並取得
  實際 PR/head 的 hosted CI。macOS 原有 PTY／SQLite／長路徑限制若仍出現，
  保留原失敗與替代環境證據，不記為本機全數通過，也不擅改無關程式。
- 獨立 release-sensitive code/docs review、必要 Security Diff Scan 與正式
  gate 均須覆蓋實際內容。已有 PR 後，每個新 head 都作完整 base-to-head
  Merge Review，再分別核對 hosted CI、review threads、receipt 與專用 App。

審查須分類 source/package version、candidate preparation、publication truth、
active guidance、historical records；測試通過不足以單獨判定可發行。
Findings 按需求關係、實際可達風險及修補代價判讀，不為防止有管理權者蓄意
改寫可信控制而擴大工作。保留原始失敗、處置與替代證據；未完成項目不記 Passed。
繁中按共用寫作契約抽查；英文機器欄位維持原樣，不聲稱完整 STE 符合性。

## 最後發布邊界

候選完成後，呈現實際 commit、annotated tag `v0.41.1` 與 Release 本文，
核對遠端同名 tag／Release 是否衝突、來源身分與所有必要 gates，再請使用者
確認實際建立 tag 及發布。未取得確認前不建立任何 tag 或 draft／正式 Release。
後續發布成功須分別讀回 tag object、dereferenced commit 及 Release target、
draft／prerelease 狀態；不回寫歷史候選記錄來充當發布證據。
