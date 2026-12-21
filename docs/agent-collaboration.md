# 跨代理協作指引

單端或無 AI 的貢獻者可依 [CONTRIBUTING](../CONTRIBUTING.md) 工作。維護團隊負責補足必要的平台驗證。以下整理[分工與待驗方案](plans/evidence-improvement.md#維護責任與共同審查)，不授予聯絡、資料傳輸、修改或發布權。

## 交辦前與收件後

- 先核對當次授權、雙方身分、專案、工作位置、能力及可分享範圍。GitHub 保存正式成果。使用 Reason Network 協調時，只傳必要且獲准的資料。未確認對象時不傳送。
- 依 P7 分工，Codex 負責整合、共用判定與 Codex 端。Antigravity 自 A 起在授權內盤點能力、參與介面設計與資格核對。Neon 的正式審查資格待證。無法核實時只列補充意見，缺少必要審查即阻擋。
- 依計畫指定工作包識別、精確基準、範圍、可寫路徑、期限及驗收。確認指定接收者回覆收訖，每包同時只有一人寫入。交棒依[接手指引](handoff.md)核對在途結果。逾期、分工衝突或版本漂移時先停下核對，不靠重送解決。
- 安全或證據分歧未解就暫停相關操作。架構、路線或命名爭議經兩輪質疑仍未解時，列出雙方主張、證據、反例、成本與可推翻條件，交維護者裁決。

## 如何查核同一候選

[P7 協作模式](plans/evidence-improvement.md#協作模式與放行證據)要比較共用 clone 的獨立工作樹（A）、不同 clone 經授權直讀原候選（B1）及受控重建（B2）。這些路徑與重大變更雙端審查仍待驗證。工作樹分開不保證技術禁寫，同一 HEAD 也無法證明未提交內容相同。

現行放行依[審查契約](../vendor/engineering-workflow-core/contracts/review-and-security.md)及[安全升級政策](../policies/security-review-escalation-policy.md)。需要雙審時，兩位合格審查者均須獨立於作者、共同設計者與彼此，先各自封存結果再交叉查證。必要的 Security Diff Scan 另核對工具快照、實際覆蓋、完成讀回與處置。

提交前核對實際候選，推送前再核對提交物件、身分、完整範圍與目的地。修正或漂移後重新確認證據適用性。建立 PR 後另依[合併審查契約](../policies/exact-head-merge-review-contract.md)審查最新完整差異。
