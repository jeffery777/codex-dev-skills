# Implementation Plan

## Objective

## Source Of Truth

## Ordered stages (multi-stage objectives)

Record the verified source and revision, overall acceptance, approved changes
and authority limits. Keep the full ordered project_plan from the context
continuity template up to date, including pending decisions and user reports.

## Task Slices

## Ownership

## Affected Files

## Verification

## Review Plan

Identify the governing policy, its authority and scope. State the risk and
rationale. Reassess when scope, design or impact changes. Keep routine work
brief. For any exception, verify the policy basis, approving authority and
decision for this candidate, check and delivery action. Record the reason,
limits and residual risk. Keep non-waivable requirements in force.

- For high risk, link the design revision, independent deep design review
  and threat analysis before implementation. Record their completion times
  and the implementation start time.
  Mark late or unknown timing explicitly and resolve gaps before proceeding.
- Decide separately whether security review, Security Diff Scan and a
  full-repository scan apply. Cite the rule for any non-applicable check.
  Plan required checks as soon as a meaningful change is available.
- For each required check, identify the owner, expected candidate and scope,
  qualification requirements and the action blocked by missing evidence.

- Review primitives:
  - `<code-review | docs-review | code-review-deep | none>`
- Formal gates:
  - `<code-review-gate | docs-review-gate | none>`
- Formal gate trigger:
  - `<commit readiness | PR readiness | merge readiness | explicit repo-policy blocking decision | none>`

## Rollback Or Recovery

## Open Questions
