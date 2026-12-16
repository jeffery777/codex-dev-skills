---
name: planning
description: Clarify an ambiguous development request or plan a change when scope, assumptions, DoD, or verification need definition before implementation.
---

# planning

Runtime compatibility: shared

僅限 filesystem 安裝，令 `root="${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}"`。
先依 `$root/orchestration/policies/core-contract-loading.md` 執行
`python3 "$root/scripts/validate-core-contract-snapshot.py" --root "$root" --layout filesystem`。
驗證失敗即停止相依工作。成功後從 `$root/orchestration/core/contracts/` 讀取
`workflow.md` 與 `authorization-and-stops.md` 全文，勿回退至原始碼的 vendor 路徑。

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

## Purpose

Use this skill when the user asks for a plan, implementation outline, task breakdown, or risk assessment before code changes.

## Workflow

1. Read the requested scope, repo instructions, README, relevant docs, and current git state when available.
2. Identify facts separately from inference. Assess actual risk and unknowns at
   task start and when scope/design changes; unknown is not low. Apply Risk,
   Review Timing And Evidence Lifecycle in the engineering policy above. Plan
   early independent deep design/security review for high risk, then deep code
   review and necessary proportional scanning as substantial diff becomes available.
3. Define the smallest coherent task slices. Apply Lightweight Requirements
   Traceability in the engineering policy above: connect sources, conditions to
   preserve and planned verification in the existing plan.
4. List assumptions, risks, human gates, and verification commands.
5. Stop before editing files unless the user explicitly asks to continue into implementation.

## Output

- Objective
- Requirement sources and conditions to preserve
- Proposed task slices
- Definition of Done
- Risks and human gates
- Verification plan
