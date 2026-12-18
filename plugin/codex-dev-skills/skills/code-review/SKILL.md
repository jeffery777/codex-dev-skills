---
name: code-review
description: Review code or mixed changes read-only for bugs, regressions, risk, and missing tests. Use for ordinary review requests without editing or publishing.
---

# code-review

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

Use this skill for routine review of working-tree, branch, or patch changes.

## Rules

- Review mode is read-only.
- Findings lead the response.
- Prioritize correctness, regressions, missing tests, contract risk, security baseline issues, and operational risk.
- Do not declare readiness only because tests pass.
- Bind run/skip/fail and failure causes to observed tool evidence. Separate static
  inference and unverified claims; never describe an unexecuted command as run.

## Workflow

1. Inspect repo instructions and current state.
2. Identify the diff range or changed files. Before the first review, route changes
   affecting CI admission, installers, security, data or cross-module contracts
   to `code-review-deep` (or the applicable security review); use the verified
   model/effort for that risk without waiting for a failed retry.
3. Read the changed code and relevant call sites. Reassess risk on scope/design
   changes; unknown is not low. Review early substantial diffs under the
   engineering policy's Risk, Review Timing And Evidence Lifecycle, including
   applicable security scanning. Check actual revision/uncommitted scope,
   assumptions and affected-boundary coverage before reusing evidence; retain
   unresolved/intermittent failures and their original context.
4. Apply Lightweight Requirements Traceability in the engineering policy above.
   Compare the changed behavior and preserved conditions with their requirement
   sources and actual verification evidence; check related references proportionally
   and report uncovered conditions, not just whether tests pass.
5. Report findings with file and line evidence.

依變更風險檢查受影響的完整執行路徑與上下游契約；必要時包含有效配置、
實際執行環境、失敗／部分成功、重試及恢復情境。專案特定矩陣採按需 overlay，
不要求每個小改動執行全套情境。
受影響路徑涉及 parser／外部函式庫、外部命令、環境傳遞、輸入 loader/builder 或產物
producer/consumer 時，按需讀取 [整合接點參考表](references/integration-boundaries.md)，
只採用相關列；單純局部變更不額外載入。
找到第一個問題後繼續其餘獨立檢查，集中回報已查證 findings；受阻或缺少環境的
項目標示未驗證。可引用仍有效的必要測試證據，依新變更、失敗或疑慮補最小
安全驗證；靜態、mock 或本機結果不能代替尚未驗證的實際 runtime 行為。

## Output

Use the applicable sections below; omit empty sections unless repository policy
requires them. Keep the reviewed revision/diff, scope, evidence and verification
limits explicit even when no findings are found.

- Executive Summary
- MUST-FIX
- SHOULD-FIX
- NITS
- Questions
- Re-runnable Verification Commands

- Lesson candidates: apply the Codex knowledge policy through the shared adapter above; write none when no candidate applies.
