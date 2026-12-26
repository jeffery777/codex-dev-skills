# Merge Review Report

## Readiness Dimensions

- Content Review: `PASSED | BLOCKED | NEEDS_HUMAN_DECISION`
- Platform Enforcement: `VERIFIED | UNVERIFIED | BLOCKED | NOT_CONFIGURED`
- Overall Formal Gate: `READY | BLOCKED | NEEDS_HUMAN_DECISION`

## Base And Head

- Repository:
- Change-request provider/type/number/URL, when present:
- Change-request state, when present:
- Base revision:
- Head revision:
- Merge-base revision:
- Diff/range digest:
- Review mode: `merge-review | merge-review-deep`
- Pre-commit evidence reused and applicability rationale:

## DoD And Content Coherence

- Code/config/spec behavior compared:
- Documentation claims compared:
- Version/package/generated-artifact parity:
- Changed user-visible behavior and docs disposition:
- Stale names/commands/paths/feature states/compatibility claims checked:

## Blocking Findings

## Non-blocking Findings

## Deterministic Verification Evidence

- Repository-provided commands/results:
- Security Diff Scan scope/source revision/result when required:

### Security evidence

Use the governing policy and plan. Record security review, Security Diff Scan
and full-repository scan separately. Cite the reason for non-applicability.
Keep capability (including UNAVAILABLE), execution (including NOT_RUN or
UNKNOWN) and verdict distinct. Use only shareable references.

- Verify each original report comes from an approved source. Check the tool,
  completion and actual coverage against the required scope. Verify runtime,
  model, independence and effective read-only access where required.
- Compare each actual target with the repository and candidate above.
  Check base, head, merge base and complete diff digest for changes, including
  any uncommitted content in scope. Check the snapshot for a full scan.
  Record actual scope, source revision, result, exclusions, limitations,
  unresolved findings and dispositions.
- Stop the dependent action on missing, partial, stale or conflicting evidence.
  A later success alone cannot close an earlier finding. Identify the gap,
  owner and recovery step. Read back unknown requests before retrying.
- For a policy-permitted exception, record the authority, decision, reason,
  candidate, check, delivery action and residual risk. Never mark an unrun
  check as passed or waive mandatory independence, exact-head or authorization.

An official scan cannot replace a required independent reviewer or vice
versa. Never use adoption as a read-only preview. It can register findings
before rejecting incomplete coverage.

## Finding Dispositions

- Finding ID/severity/disposition/evidence:

## Provider Enforcement Profile

- Selected profile: `<provider profile | none>`
- Provider-native pipeline/check evidence:
- Unresolved discussions/threads/approvals:
- Provider receipt/status/readback, when required:
- Provider evidence revision and readback time:
- Provider-specific validation result:

### GitHub Profile Details (only when selected)

- Contract: `exact-head-merge-readiness/v3`
- Required hosted CI identity/run/head/conclusion:
- Receipt ID/URL/body digest/readback:
- Dedicated GitHub App and check identity:
- Native latest/final drift readback:

## Release-State Classification (when release-sensitive)

- Repository source/package version:
- Candidate preparation:
- Annotated tag and configured provider publication truth:
- Active guidance:
- Historical point-in-time records:
- Transition safety and provider-specific readback:

## Residual Risk

## Required Human Gate

Content review and provider enforcement record evidence only. State the
separate merge authority or human decision still required.
