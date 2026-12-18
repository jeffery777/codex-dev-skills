---
name: code-review-deep
description: Deep read-only code review for high-risk changes involving security, data, packaging, migrations, external integrations, or cross-module contracts.
---

# code-review-deep

Runtime compatibility: shared

工程階段與完成標準共用 `../../policies/engineering-workflow-contract.md`；
filesystem 安裝改讀 `${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/engineering-workflow-contract.md`。
Runtime 操作依當次 adapter 與能力證據選取，既有 Codex qualification 仍適用。

執行方式選用：先讀 `../../policies/reusable-workflow-contract.md` 的
`Contract-Preserving Capability Selection`；本地安裝改讀
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/reusable-workflow-contract.md`。
可重用契約相容的原生／內建／本地執行結果；本技能的必要步驟、證據與輸出仍適用。

Code Mode tool orchestration: follow
`../../policies/code-mode-tool-orchestration-policy.md` relative to this skill in source or plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/code-mode-tool-orchestration-policy.md`
after filesystem installation.

審查程式碼或合併差異時，先依 `../../policies/reusable-workflow-contract.md` 的
`Project Review Checks` 選擇唯讀工具並核對證據。filesystem 安裝改讀
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/reusable-workflow-contract.md` 的同名小節。

## Purpose

Use this skill when routine review is not enough because the change has material blast radius or hidden failure modes.

## Additional Focus

- data integrity and migration rollback
- permission and identity boundaries
- sensitive data handling
- dependency and packaging risk
- concurrency and idempotency
- cross-module contracts
- observability and failure modes

## Workflow

Follow `code-review`, then add adversarial checks for edge cases, stale assumptions, rollback gaps, and evidence quality.

High-risk work uses independent deep design review and threat/security analysis
early, then deep code review when implementation exists and necessary proportional
scanning as substantial diff becomes available. Do not wait for a final candidate;
use the engineering policy's timing and lifecycle, and bind actual scope/evidence.

首次 triage 即按風險選擇深入審查及合適的已驗證模型／effort；CI 放行、installer、
安全、資料與跨模組契約不等待重試門檻。零 findings 不等於已證明沒有漏報。

涉及 parser／外部函式庫、外部命令、環境傳遞、輸入 loader/builder 或產物 producer/consumer 時，
依 `code-review` 的 [整合接點參考表](../code-review/references/integration-boundaries.md)
檢查相關邊界；不因 deep review 一律擴成全套環境矩陣。

## Output

Use the `code-review` output structure and add a Deep Risk Notes section.
