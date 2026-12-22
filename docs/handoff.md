# 接手專案的第一步

接手者要能在沒有舊對話的情況下，說明已驗收的範圍、仍在進行的操作，以及自己能做的第一件事。這一頁提供查證入口。當次權限、工作目錄與接收者識別留在受控交接紀錄。原始證據依既有規範保存，交接紀錄只提供可核實的引用，不另建權威帳本。

## 同一專案換協調者

1. 先讀 [AGENTS.md](../AGENTS.md) 和[接棒流程](context-continuity.md)。依原始目標核對完整有序計畫、交接紀錄與兩個摘要值。逐項對照已完成及剩餘工作，包含受阻項。找不到原件或摘要不符就停止接管。
2. 唯讀核對實際專案、遠端、分支、HEAD、上游、工作樹與索引。分開檢查未追蹤檔、當地與遠端主線差異、Issue、PR、執行中的工作和未讀回的請求。不要假設開啟專案就位於主線。依 [CONTRIBUTING](../CONTRIBUTING.md) 選擇後續工作位置，保留無關修改。
3. 讀回原協調者停寫證據，核對[協作分工](agent-collaboration.md)、接手範圍與實際授權。接收者回報身分、摘要、版本、未決事項、下一項工作和停止條件。雙方核對成功才移交唯一寫入與回報責任。排隊、沉默或結果不明時先查原請求，雙方都不寫入、不重派。
4. 若只是同專案換任，沿用已核對的專案身分。另案更名時才依[遷移計畫](plans/evidence-improvement.md#候選名稱遷移及交接)處理新舊來源、回復與雙端接手。保留 Batch D 的無舊對話測試和缺證反例，不能由文件存在推定已通過。

## 從哪裡查驗成果

| 階段與設計依據 | 當時交付的查證入口 |
|---|---|
| [P0～P3](plans/graph-engineering.md) 基準、工程方法、評測與唯讀任務圖 | [PR #459](https://github.com/jeffery777/codex-dev-skills/pull/459) 與 [S1～S4 清單](plans/graph-baseline.md) |
| [P4 證據圖](plans/evidence-graph.md) | [PR #461](https://github.com/jeffery777/codex-dev-skills/pull/461) |
| [P5 任務協調](plans/task-coordination.md) | [PR #463](https://github.com/jeffery777/codex-dev-skills/pull/463) |
| [P6 任務恢復](plans/task-recovery.md) | [PR #465](https://github.com/jeffery777/codex-dev-skills/pull/465)、[審查收據](https://github.com/jeffery777/codex-dev-skills/pull/465#issuecomment-7898376016)及 [v0.50.0 發行紀錄](https://github.com/jeffery777/codex-dev-skills/releases/tag/v0.50.0) |

[P7 計畫的交付](https://github.com/jeffery777/codex-dev-skills/pull/467)只涵蓋規劃。進入 A 前，依[前置條件](plans/evidence-improvement.md#前置與待驗假設)讀回 P2～P6 驗收原件、對照合併樹和後續差異。公開連結無法證明本機部署或重建歷史盲評。缺件、無讀權或漂移未釐清時，列出受影響的實驗及解除條件，暫停該部分。

## 後續決策

依 [P7 計畫](plans/evidence-improvement.md)先量測重複工作成本，再隔離重播、獨立盲評，最後記錄採否與回退。原生 Persistent 只作選項，線上試驗預設零呼叫、零支出，排除 Responses API 24h 模式。

依 [Roadmap](roadmap.md) 與 [P8 評估](plans/platform-capabilities.md) 分開追蹤平台支援與選配。即使六項選配均未採用，P9 仍依授權推進 Antigravity 介面。P10 驗兩端獨立使用、協作、版本適應及全生命週期成本。P11 視需求再評估第三端。Agent Delivery Steward 僅為第一順位候選，名稱、清理、遷移和部署各自核對授權。
