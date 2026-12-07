# Issue #407 — CLI 0.174／Desktop 接口相容性修補

追蹤：[Issue #407](https://github.com/jeffery777/codex-dev-skills/issues/407)。

## 目標、來源與分層

從已同步的 main `1ed9c9f395a524f84e211eae0de572d68293bff2` 修補既有接口。
Issue 已讀回為 open；遠端 `codex/issue-407-runtime-compat-0174` 與本機
HEAD／upstream 已核對同一 SHA，才開始 tracked edits。主代理沿用 local
checkout，保持單一 writer；既有 #385 未追蹤研究檔不納入、不改寫。

共享層繼續負責任務、授權、驗證、review 與完成標準。CLI／TUI／App Server
與 Desktop 各自依當次完整公開接口選路；不修改固定 Core v0.5.0 的完整
31 檔，不互借 payload 或 runtime 資格。

## 需求與驗收

| Issue 需求 | 修補範圍與保留條件 | 驗證 |
| --- | --- | --- |
| R-01 | `list_threads.projectId` 只用於 ChatGPT、history、active chats，值取自 `list_projects`；cursor 綁定相同 source、host、project、archived 條件，改變條件從首頁重查 | 當次完整 schema、聚焦契約測試、獨立語意審查；不查私人 history |
| R-02 | 說明 exec 的 configured／saved approval 繼承及非互動拒絕；保留 executor 明確 sandbox／never 與既有 private clone；App Server 路徑分開 | 兩個 CLI 各三項公開 help／argv／plugin JSON 檢查、選定公開 App Server schema 欄位核對；不宣稱 live enforcement |
| R-03 | 新增當輪相容性紀錄與索引；Desktop updater 結果只代表設定通道，callable 缺席只限當次入口，保留 fallback | 版本／公開 updater／完整 callable 證據，文件與 generated plugin 一致 |
| R-04 | 準備 patch `0.41.2`，同步 catalog／installer／plugin 版本及新準備紀錄；先審查固定 payload A，再以真實 A SHA 追加 mapping B | 離線 release-state／封裝／Core、安裝往返與拒絕／回復測試、獨立深入 review、必要 SDS 與正式 gate |

本次只修正既有接口契約，沒有新增技能、executor 或共享能力，採 patch，
不採 minor `0.42.0`。來源／封裝版本、候選準備、GitHub 發布、已安裝與
session 載入分開；舊 release notes 保持點時原文。

## 風險、切片與證據

History 查詢邊界、approval 說明與安裝來源具跨接口／資料及供應鏈影響，
採深入設計／安全分析、實作後深入 review 與比例適當的 Security Diff Scan。
必要 reviewer 先核對有效唯讀條件；未有當次適用的控制或使用者明確例外時，
必要獨立審查保持未完成，不用作者自審代替。

先完成設計審查，再修補來源文件／測試、生成 plugin 及準備版本。Payload A
完成該階段驗證、review／scan 與 gate 後才 commit；尚未註冊的新 catalog
不是 install-ready。Mapping B 只追加實際 A，不改 A 受管 payload、不用
placeholder，不更動既有 22 筆來源。兩階段各保留實際 diff 與證據綁定。

原始證據保存於忽略的 `.work/verification/407/` 與 `.work/review/407/`。
各驗證 checkout 都用自己的 `scripts/project-python` 選取 Python 3.12.9
並核對 PyYAML，不複製 `.venv` 或改用 system Python。完整候選依適用
repository checks、安裝往返、獨立 code/docs review、必要 SDS 與 gate 驗收。
PR 每個新 head 另做完整 base-to-head Merge Review；hosted CI、review
threads、receipt 與專用 App 另核對，不以 pre-commit verdict 替代。

不新增 Cloud dispatch、真實 session／worktree lifecycle、wrapper、模型
路由、全域設定、安裝、部署或清理；Tag／Release 發布保留使用者最後確認。
公開記錄只留必要且去識別的結果，不收私人 paths、IDs、logs 或 runtime state。
英文技術文字尚未完成完整 ASD-STE100 符合性驗證；繁中不宣稱符合該標準。
