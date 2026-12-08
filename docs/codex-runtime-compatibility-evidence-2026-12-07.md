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
後續實際 reviewer resume 出現 human-approval warning，推翻「root 前綴足以
設定 Never」的原判斷。獨立設計複核 D-01 對照該 tag 的
[SharedCliOptions forwarding](https://github.com/openai/codex/blob/rust-v0.174.0/codex-rs/cli/src/main.rs#L1224)、
[Exec dispatch](https://github.com/openai/codex/blob/rust-v0.174.0/codex-rs/cli/src/main.rs) 與
[Exec config selection](https://github.com/openai/codex/blob/rust-v0.174.0/codex-rs/exec/src/lib.rs)：
root `--ask-for-approval never` 是 TUI 欄位，未轉交 Exec；固定 `-c` overrides
會轉交，resume／fork 也辨識該明確選擇。本輪因此將 exec executor 的固定
argv 改為 `-c 'approval_policy="never"'`，維持原宣告的 Never 契約。

Sandbox、cwd、private clone、UUID、環境與非遞迴／外寫限制保持；不接受
caller config，也不修改使用者 config 檔。Override 可能保留於所得 session
及後續 turns，仍須精確 session-action 授權；Never 可能讓先前人工核准政策
攔下的 sandbox 內命令執行，不能稱為毫無執行語意影響或可越過 managed
限制。App Server 另傳自己的 `approvalPolicy: never`，程式保持不變。
無 warning 不能反向證明 effective Never；fake／help、該次 reviewer 觀察
及上游 source 是不同證據，不以它們宣稱完整 handoff lifecycle／sandbox 資格。

新版 Cloud／environment、TUI 顯示與登入能力是供應商可選功能，沒有本次
需求依據擴充 adapter。共享層繼續擁有任務選取、授權、驗證、review 與完成
標準；CLI／TUI／App Server／Desktop 保留各自 payload、身分與資格。

## 版本、驗證與保存界線

建議並準備 patch `0.41.2`，修正既有契約，沒有新增技能或共享能力，不採
minor `0.42.0`。來源／封裝、候選準備與 GitHub 發布分開；歷史 notes 不回寫。
先固定已審 payload，再以其真實 SHA 追加 mapping B；尚未完成 B 時不稱
install-ready。安裝來源、往返／拒絕／回復、完整候選審查及 exact-head gate
依 [計畫](plans/issue-407-runtime-compat-0174.md) 用實際輸出核對。原 A 在
尚未登錄／發布前發現 D-01，保留原 commit 與掃描，改以新已審 A2 作最終 pin；
不覆寫 ref 或以舊 verdict 代替新內容驗收。這是該候選的事實／安全缺陷修正，
不是為後續發布回寫歷史 notes。

六項 CLI checks 與 schema 匯出不證明應用 lifecycle、模型品質、live sandbox、
Cloud 或 Desktop 可見性。這些功能實測為 NOT_RUN；既有未解 Issue 不因本輪
文件／parser 證據關閉。必要獨立審查透過正式唯讀控制核對，與 adapter 的
live lifecycle 資格分開；不將角色名稱、文句承諾或乾淨 diff 當技術隔離證據。

Raw verification／review 與失敗原因、修正、替代證據存放忽略的 `.work/`
目錄，不提交私人 paths、IDs 或 logs。英文接口文字按簡明原則編寫，尚未
完成完整 ASD-STE100 符合性驗證；繁中不宣稱符合該英文標準。
