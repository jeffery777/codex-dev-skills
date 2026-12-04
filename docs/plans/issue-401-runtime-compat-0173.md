# Issue #401 — CLI／Desktop 接口相容性維護

追蹤：[Issue #401](https://github.com/jeffery777/codex-dev-skills/issues/401)。

## 目標與分層

重新評估 CLI 0.173.0 與 Desktop 公開接口，修正既有 adapter 的操作契約。
共享工作流保留任務選擇、授權、驗證、review 與完成標準；CLI、CLI/TUI、
App Server 與 Desktop 各自核對當次能力，不借用其他入口的 payload 或資格。

## 需求與驗收

| 需求 | 修改與保留條件 | 驗證方式 |
| --- | --- | --- |
| D401-01：依當次 schema 選 target | 保留 project／projectless、精確 projectId 與 host；Cloud 只在完整 schema 支援且已明確授權時使用，缺少 target 不自動改目的地 | focused docs tests、獨立契約審查 |
| D401-02：正確查詢附件與來源 | 使用 list_attachments；缺項不證明工作樹不存在或無 owner。sourceRoot 接受範圍與既有授權分開，保留單一 writer、ref、cwd、permissions 及未知結果讀回 | focused docs tests、公開 schema／唯讀回應核對、安全審查 |
| D401-03：history 分頁 | 區分 recent 與 history；cursor 綁相同 source／host／archived，空頁有 cursor 仍須續查；歷史清單不作 sidebar complete-list 證據 | focused docs tests、公開 schema／唯讀分頁核對 |
| 保留共享層與 CLI 邊界 | 不修改固定 Core、CLI executor、模型路由、全域設定或 installer 行為；同步既有 generated plugin | 兩個 CLI 的公開 parser checks、App Server schema 比對、Core 與封裝一致性驗證 |
| R402-P01：安裝來源閉包 | 更新 Desktop 能力描述以區分 catalog 身分，先審核並固定 payload A，再以真實 A SHA 追加來源映射 B；保留所有歷史映射、Core、mode 與拒絕未知來源的 guard | 固定來源清冊檢查、安裝／升降版／拒絕測試、完整 hosted CI、獨立深入審查及必要 SDS |

先完成 GitHub Issue 與 Issue-ID 遠端分支讀回、本機同步及身分核對，才開始
tracked edits。主代理為單一 writer；設計與實作採獨立唯讀深入審查，差異完成後
做比例適當的 Security Diff Scan。審查發現先修正，再按受影響範圍重驗與複審。

## 證據與交付界線

原始測試、runtime snapshot、review 與 scan 證據依 [文件分類](../README.md)
保存於忽略的 `.work/verification/401/`、`.work/review/401/` 或工具管理的儲存區。
本檔是需求與驗證計畫，不是執行收據。歷史相容性與 release 記錄保持原狀。

公開 help、schema、fixtures 與唯讀 registry 不能證明真實 lifecycle、sandbox
enforcement、模型品質或 Desktop 可見性；每個入口的未驗證部分分別保留。
本次不增加 wrapper、真實 thread／worktree lifecycle、Cloud dispatch、發行、
安裝、部署或清理，也不因支援新模型或 transport 就自動換用。

英文接口文件採簡明原則，尚未完成 ASD-STE100 全面符合性驗證；繁中不宣稱
符合該英文標準。版本與發布仍依既有 release-state 契約另行處理。

## 安裝來源準備階段

R402-P01 補齊同一 adapter 維護的安裝閉包；不改 installer 執行、權限或安全
邏輯。Catalog 的 Desktop 能力描述形成不同的完整身分，source/package 版本
維持 `0.41.0`；這不代表新版本發行。沿既有固定來源流程，先對 payload A
完成必要審查與準備驗證並建立不可變 commit，再以其真實 SHA 追加第 21 筆
映射 B。既有 20 筆保持原值，不以 placeholder SHA 或同 digest 不同 payload
繞過檢查。A 僅是準備輸入，不能宣稱可安裝或 PR ready；B 完成完整安裝／
回復／拒絕驗證、審查與必要 SDS 後才交付。歷史 release notes 不回寫。
