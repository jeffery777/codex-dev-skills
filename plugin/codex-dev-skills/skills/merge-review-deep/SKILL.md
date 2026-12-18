---
name: merge-review-deep
description: Higher-scrutiny merge review for high-risk, release-sensitive, or policy-required changes.
---

# merge-review-deep

Runtime compatibility: shared

Code Mode tool orchestration: follow
`../../policies/code-mode-tool-orchestration-policy.md` relative to this skill in source or plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/code-mode-tool-orchestration-policy.md`
after filesystem installation.

For release-sensitive review, follow
`../../policies/release-state-contract.md` relative to this skill in source or
plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/release-state-contract.md`
after filesystem installation.

Exact-head content evidence: follow
`../../policies/exact-head-merge-review-contract.md` relative to this skill in
source or plugin checkouts, or
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/exact-head-merge-review-contract.md`
after filesystem installation when a change request exists or merge readiness
is assessed.

審查程式碼或合併差異時，先依 `../../policies/reusable-workflow-contract.md` 的
`Project Review Checks` 選擇唯讀工具並核對證據。filesystem 安裝改讀
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/reusable-workflow-contract.md` 的同名小節。

## Purpose

Use this skill for high-risk, release-sensitive, or policy-required merge review where routine `merge-review` is insufficient.

This is a deeper review primitive, not the formal branch readiness gate. Use `merge-readiness-gate` when a workflow must summarize evidence into a branch readiness decision before PR handoff, merge readiness, or final human approval. The deep review result is evidence only; it does not authorize commit, push, merge, deploy, platform comments, review submissions, or other external writes.

## Additional Focus

- closure quality for prior findings
- rollback or recovery path
- security and privacy readiness
- data or migration safety
- stale artifact reuse
- hidden regression risk
- release and operational evidence
- transition-safe release state across source/package, candidate,
  publication, active-guidance, and historical-record roles

## Workflow

Use the `merge-review` workflow with the additional focus above in one review
pass. Verify evidence from source files and commands rather than relying only
on summaries; two complete consecutive reviews are not required by this skill.

Re-evaluate whether pre-commit review evidence still applies to the exact head.
After a fix, rerun the appropriate review over the smallest scope that proves
the remediation and affected boundaries. Assess Security Diff Scan applicability
under the exact-head contract, recording scope and rationale when not applicable.
Retain required scans and blocking unresolved material security risk; widen
review or scan scope when their assumptions changed. A changed change-request head always requires a new
complete base-to-head Merge Review.

Independently inspect any provider enforcement profile selected by repository
policy. For the optional GitHub profile this includes its dedicated App,
check/run identity, live-head attachment, strict JSON receipt digest, and
upstream-CI exclusion. Provider evidence is reported separately from content
review and never authorizes merge.

For a release-sensitive change, classify every relevant assertion into the
five release-state roles, run the offline release-state validator, and verify
that active guidance remains true after successful publication. Distinguish
pre-mutation payload/conflict checks from provider-specific post-mutation readback;
neither tests nor a proposed tag/Release payload prove publication.

## Output

Use the `merge-review` output structure and add Deep Gate Notes.
