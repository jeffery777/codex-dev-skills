# Codex runtime compatibility evidence — 2026-12-07

Issue [#407](https://github.com/jeffery777/codex-dev-skills/issues/407)，來源基準
`1ed9c9f395a524f84e211eae0de572d68293bff2`。Issue、遠端分支與本機
`codex/issue-407-runtime-compat-0174` 已依序讀回後才開始修改。

## 入口與證據範圍

| 入口 | 當輪直接證據 | 限制 |
| --- | --- | --- |
| Standalone CLI | `codex-cli 0.174.0`；三項公開 help／production argv／plugin JSON checks 通過 | Parser 證據，不代表真實 session、saved policy 或 sandbox enforcement |
| Desktop application | bundle ID `com.openai.codex`；`26.1201.41126`／build `33981`／`prod`；官方 `check_app_update` 回覆 `up_to_date` | 只代表設定 updater 當時沒有 eligible update，不是全域最新版本或其他 channel 資格 |
| Desktop-bundled CLI | `codex-cli 0.174.0-alpha.17`；相同三項檢查各自通過 | 獨立 executable，不替代 Desktop native 驗收 |
| App Server | 兩個 CLI 各自匯出公開 schema；本次用到的 ThreadStart／Resume／Fork、TurnStart、ThreadRead 與 ListMcpServerStatus params 欄位一致 | 只核對選定欄位，未測完整協定或 live lifecycle |
| Desktop native | 當次完整 callable schema 支援 history 的 `projectId`；僅 ChatGPT、history、active chats，ID 來自 `list_projects` | 未讀私人 history、建立／分叉 task 或建立／附加工作樹 |
| Shared Core | 固定 v0.5.0 的完整 31 檔驗證通過 | 共用義務與 bytes 不變，不因接口更新取得 runtime 資格 |

當次正式 callable 清單未列 `create_worktree`／`attach_worktree`，只記為此
入口的觀察，不能推定其他 host／版本永久移除。既有能力發現與手動 fallback
保留；不以新 thread、private state 或 wrapper 模擬缺少的操作。

## 必要修補與維持現狀

R-01 修補 history 指引：選填 `projectId` 只用於 `mode: "history"`、
`source: "chatgpt"`、`archived: false`，從 `list_projects` 取得精確私人 ID。
Cursor 必須保留相同 source、host、project、archived 選取；任何條件改變，
省略 cursor 從首頁重查。空頁有 cursor 仍續查；history 不是 sidebar 完整清單。
同步三處既有指引、generated plugin 與契約測試，不新增查詢 executor。

R-02 對照 [CLI 0.174.0 release](https://github.com/openai/codex/releases/tag/rust-v0.174.0)
及 [approval 修正 #63515](https://github.com/openai/codex/pull/63515)：新 exec
使用 configured approvals；resume／fork 分別繼承來源 policy 與 reviewer，
明確 CLI override 可改所提供的設定；非互動 exec 立即拒絕需要互動核准的請求。
本專案 executor 已明確傳 sandbox 與 `--ask-for-approval never`，App Server
另傳自己的 `approvalPolicy: never`；本輪補說明，兩個 executor 不改寫。
不從 help 成功推定繼承或拒絕已實測，也不以 `never` 推定任意工具皆已隔離。

新版 Cloud／environment、TUI 顯示與登入能力是供應商可選功能，沒有本次
需求依據擴充 adapter。共享層繼續擁有任務選取、授權、驗證、review 與完成
標準；CLI／TUI／App Server／Desktop 保留各自 payload、身分與資格。

## 版本、驗證與保存界線

建議並準備 patch `0.41.2`，修正既有契約，沒有新增技能或共享能力，不採
minor `0.42.0`。來源／封裝、候選準備與 GitHub 發布分開；歷史 notes 不回寫。
先固定已審 payload A，再以真實 A SHA 追加 mapping B；尚未完成 B 時不稱
install-ready。安裝來源、往返／拒絕／回復、完整候選審查及 exact-head gate
依 [計畫](plans/issue-407-runtime-compat-0174.md) 用實際輸出核對。

六項 CLI checks 與 schema 匯出不證明應用 lifecycle、模型品質、live sandbox、
Cloud 或 Desktop 可見性。這些功能實測為 NOT_RUN；既有未解 Issue 不因本輪
文件／parser 證據關閉。必要獨立審查透過正式唯讀控制核對，與 adapter 的
live lifecycle 資格分開；不將角色名稱、文句承諾或乾淨 diff 當技術隔離證據。

Raw verification／review 與失敗原因、修正、替代證據存放忽略的 `.work/`
目錄，不提交私人 paths、IDs 或 logs。英文接口文字按簡明原則編寫，尚未
完成完整 ASD-STE100 符合性驗證；繁中不宣稱符合該英文標準。
