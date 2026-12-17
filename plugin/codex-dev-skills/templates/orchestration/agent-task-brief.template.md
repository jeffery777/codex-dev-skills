# Agent Task Brief

<!-- Fill one bounded packet. Omit irrelevant optional fields; reference an
existing route rather than duplicating its schema. This brief grants no authority. -->

## Objective

<!-- Describe the observable result. Label optional approaches as suggestions.
The assignee may change tactics within scope while preserving required methods,
checks and safeguards. Escalate any change to the agreed outcome. -->

## Role And Current Evidence

- Role and workload: `<worker | read-only reviewer | explorer; actual workload>`
- Selected route/profile reference: `<existing receipt and exact profile identity, when applicable>`
- Runtime/model/effort: `<verified destination selection; no implicit parent inheritance>`
- Source revision and current scope evidence: `<branch, HEAD, relevant diff/evidence>`

## Scope

- Owned files/artifacts: `<exclusive bounded ownership>`
- Out of scope: `<boundaries>`
- Assigned action authority and source: `<valid parent assignment within user authority>`
- Routine decisions allowed: `<local choices within the accepted behavior>`
- For Persistent only: `<why iteration helps, time or usage limit, progress check and when to stop>`

## Files To Inspect

## Files Expected To Change

## DoD

## Verification

- Required checks: `<commands and acceptance criteria>`
- Expand or repeat only for: `<new changes, failures or unresolved concerns>`
- Evidence required for parent acceptance: `<artifacts; retain all applicable gates>`
- Execution evidence (optional): `<applicable required suites/scenarios; run/skip/fail, result and reason, or equivalent structured evidence; confirm what actually ran>`
- Boundary evidence (optional): `<mocked boundaries; actual or representative environment/input evidence; unverified scope>`

省略不相關欄位，可引用既有測試報告，不強制框架、固定格式或 attestation。
Skip 依適用判準及原因判讀，不一律算失敗；必跑情境未執行時明列驗收缺口，
不能以收集到測試、命令 exit 0 或其他 suite 通過宣稱已驗證。

## Continue And Escalate

自主完成指定工作包及必要驗證；不因內部階段切換要求再次指派。缺少資訊時，
先完成不依賴該資訊的安全部分。目標／ownership 衝突、超出範圍、未授權操作、
需產品決策的未解決風險或高風險驗證不足，回報主代理；不得自行擴權。
風險領域名稱本身不阻擋已指派的唯讀審查。複雜度超出所選角色時要求主代理
重新分類，不修改固定 profile／effort 或沿用不相符資格。reviewer 不實作修正。
驗收失敗時記錄核心檢查、原因與修正假設；按共用契約的返工政策回報能力重評，
不以工具呼叫數當修正輪次，不因重評門檻放棄已指派工作。

硬性限制無法同時滿足時，停止相依工作，交回主代理決策。列出衝突條件、
量測數據與來源、已知原因、未知事項、影響及可行替代方案。缺數據時明列缺口。
保留失敗證據，續做獨立且已授權的部分，受阻工作標為 partial 或 failed。

### Correction Record (only after an acceptance failure)

- Packet lineage and correction rounds: `<existing packet; count only hypothesized correction plus required check>`
- Core check and failure class: `<required check; implementation/reasoning | context/evidence | environment/data | permission | external result unknown>`
- Correction hypothesis and effective profile: `<testable hypothesis; actual model/effort or baseline fallback>`
- Result and next decision: `<check result; reclassify, diagnose, context assessment, recovery, or parent gate>`

## Do Not

- Do not commit.
- Do not push, create PRs, publish, merge, deploy, post platform comments, submit reviews, or perform destructive actions.
- Do not edit outside assigned scope.

## Output Required

- Changed files
- Verification evidence
- Risks and questions
- Commands run and skipped checks, with reasons
- Packet status: complete, partial or failed; parent owns overall completion
- During execution, report only blockers that require a parent decision.
- Otherwise, return one final structured receipt and do not send routine progress updates.
