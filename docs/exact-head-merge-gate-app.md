# Exact-Head Merge Gate App

This document defines the hosted control-plane boundary for the reusable
`exact-head-merge-readiness/v3` contract. The offline
`exact-head-merge-review/v1` snapshot records platform history only.

## Purpose

`Exact-Head Merge Readiness` is a required GitHub check that prevents a pull
request from merging while its exact-head Merge Review evidence is absent,
stale, malformed, or attached to another commit. It records readiness only; it
does not approve, merge, enable auto-merge, tag, publish a Release, deploy,
post a comment, resolve a review thread, or modify repository contents.

The check is published by a dedicated GitHub App, not the shared GitHub Actions
App identity. Its check context is exactly `Exact-Head Merge Readiness`.

## Trusted Controller

The collector workflow is stored and executed from the trusted default branch.
It reads GitHub metadata, normalizes a bounded snapshot, validates it offline,
and creates a fresh dedicated-App check run for each relevant evaluation of the
current live `pull_request.head.sha`. Completed checks remain immutable
history; the GitHub-native latest selector for the exact context, App, and head
identifies the authoritative prior pointer and must select the fresh
`in_progress` check before evaluation continues. The collector must re-read
the pull request before reporting success and fail closed if the repository,
PR number, base, head, merge base, or range identity changed. Its compact
App-owned `external_id` stays below the
GitHub limit and is the durable pointer to the one current receipt comment for
that repository, PR, and head. Its receipt digest locks the body selected for a
given receipt ID and sequence; changing that body requires a unique higher
sequence. Routed events are grouped by live head. Every surviving hosted evaluation,
including an ordinary comment, reconciles current platform evidence. The workflow
wraps the original event in a `reconciliation_trigger` object and passes the
platform-resolved PR/head separately; nested event data never grants receipt
authority. This deliberately avoids the reusable collector's comment-relevance
no-op: an ordinary comment can replace a pending receipt-invalidation event.
Explicit manual re-evaluation remains available for missed events; no periodic
scan runs. Ordinary PR comments therefore incur a bounded metadata evaluation
and fresh App check, but do not start Repository Validation.
The matrix and concurrency key carry the platform-read head SHA, not just the
PR number. Before success, the controller also proves through a bounded commit-
to-pulls read that this head belongs to exactly one open PR; a shared head is
failed closed because GitHub required checks are commit-scoped while receipts,
bases, merge bases, findings, and threads are PR-scoped.

The controller must not checkout, import, execute, cache, or consume artifacts
from PR-head code. In particular, it must not use a default-branch event's
`GITHUB_SHA` as a proxy for the PR head. The separate Repository Validation
workflow uses the fork-safe `pull_request` event, `contents: read`, no secret,
and no persisted checkout credential. The controller requires its policy-
pinned Git blob at both the live PR base and head before accepting the result.
It shares no artifact, cache, workspace, runner, or token with the credential-
bearing controller.

The App has only metadata/read, pull-requests/read, issues/read, actions/read,
and checks/write permissions. Store its credentials in a protected environment
that only trusted default-branch workflow code may use. Registration,
installation, protected-environment configuration, and credential placement
are independent human gates.

Repository contents and compare reads use the workflow's separate read-only
`GITHUB_TOKEN`, exposed to the collector only through
`REPOSITORY_READ_TOKEN`. The dedicated App token is never used for those
endpoints and does not receive `contents: read`. The workflow-level token has
`contents: read` and `pull-requests: read`, cannot publish the dedicated
check, and is not exposed to PR-controlled code. The collector fails closed if
the two environment selectors or resolved token values are identical.

For a single-maintainer repository, do not add an environment required-reviewer
rule to this event-driven controller: doing so queues every relevant receipt or
drift event behind manual deployment approval. Restrict deployment branches to
the trusted default branch instead. The secret boundary comes from trusted
workflow code and the absence of any PR-content execution/data path in the
credential-bearing job, not from exposing secrets to an untrusted job and
asking a reviewer to approve it.

## Evidence Contract

The normalized envelope has exactly these top-level fields:

```text
contract
receipt
platform_snapshot
gate
```

`contract` is `exact-head-merge-readiness/v3`. The local `scripts/review_execution.py`
commands run, resume and adopt bounded CLI reviews. Adoption rechecks
the original private results and adds `review_execution` to the receipt.
The hosted validator checks this evidence as an OWNER attestation. It
cannot observe a local process. A static review cannot supply a required
native scan. See `adopt --help` for the separate scan inputs. The offline
validator reads old envelopes with `--historical` only.

Use Python 3.11+ and a trusted installed copy of the executor or a separate
trusted checkout. Keep both the interpreter and the executor outside the
clean physical checkout under review for `run`, `resume`, and `adopt`.
Git must support `--attr-source` to read changes independently of the
reviewed tree's attributes. Unsupported Git stops the review. Replace
the sample values with the PR commits, selected model and effort and
verified CLI path, version and SHA-256. Keep inputs and fresh outputs private.
Example `request.json` for one role and `requirements.json` for the range:

```json
{"task":"pr173-deep","repository_dir":"/work/pr173","repository":"owner/repo","pr_number":173,"base_sha":"<base>","head_sha":"<head>","merge_base_sha":"<merge-base>","role":"merge-review-deep","model":"<profile model>","effort":"xhigh","version":"<CLI version>","binary":"/tools/codex","binary_digest":"<sha256>","brief":"/private/brief.md","timeout":900}
```

```json
{"merge_review":"merge-review-deep","range_digest":"<reviewed_range_identity_digest>","security_review":{"required":true,"rationale":"Installer changes"},"security_diff_scan":{"required":true,"rationale":"Executable changes"}}
```

Run `scripts/review_execution.py run --request request.json --output result.json`
with the Python interpreter for each required CLI role, using distinct tasks.
The static reviewer sees the brief and diff. Include required unchanged
context and verification results in the brief. Only a completed task with
an identical request supports `resume`.

### Select the runtime for a formal CLI review

The trusted role file supplies the instructions, read-only boundary and
recommended model and effort. Keep that file intact. Select the model and
effort in the private request. For every selection, independently verify
platform permission, task capability, reviewer independence and any applicable
minimum requirements before dispatch. Keep the basis with the private review
records. Stop on missing evidence, denied operations or conflicting instructions.
A different model cannot override a denial. These steps apply to formal reviews
and do not restrict personal model preferences.

For a different model or effort, use the same trusted executor for these steps.

1. Add `--preview-selection` to the intended `run` or `resume` command with a
   fresh output path. Inspect the task, role, profile digest, candidate, CLI
   version and digest, configuration and protected input digest. The preview
   does not dispatch the reviewer or grant permission.
2. After the independent checks, repeat the command with a fresh output path
   and replace the preview flag with `--confirmed-selection NONCE:SHA256` from
   the preview's `confirmation` field. Each resume uses the same request and
   session but requires a new preview bound to the next generation and prior
   result. A new task requires a new session. A CLI readback mismatch stops use.
3. Before adoption, recheck the actual execution and its evidence. Pass
   `--reviewed-selection RESULT_SHA256` once per selected non-default result,
   using its `result_digest`. Keep all other review and scan checks.

The v3 envelope retains default `review-execution/v1` rows. Configured
`review-execution/v2` rows bind each decision to one execution. The hosted
validator checks the OWNER attestation and its bindings. Digests alone cannot
prove authorization, capability or a local process. Old validators reject
configured rows. Use them only after separate trusted activation. Never
reinterpret earlier ineligible executions or use a candidate to approve itself.

Keep the same machine and account for the PR. Private records live under
`~/.local/state/codex-dev-skills/reviews/<repository-digest>/`. Keep them
while the retention period is pending. If records are lost, note unknown
prior results in `residual_risk` and keep unresolved findings open. Restore
unreadable records only from a verified private backup.

Within one repository, adoption checks unresolved findings from the same
PR or the same head. If the PR number changes, resolve the findings on
that head. Run the required roles for the new PR. An execution from
another PR cannot fill a role. Compare the current PR number and head
with the run that reported each finding. If both differ, for example
after a fix on a replacement PR, carry unresolved findings forward
manually and record the limit in `residual_risk`.

If registration stops, confirm the process has ended. Keep all records
in place. If the ledger already says `running`, do not move the run.
Use a new task ID and account for any findings before adoption.

For the two registration failures below, stop adoption until recovery.
With intact storage, confirm the interrupted generation has no `input`,
`stdout`, `stderr`, `result.json` or `failure.json` and the CLI did not
start. Record the interruption. Follow the [review artifact policy](../policies/review-artifact-policy.md).
Check retention, protected records, other users, scope and the move
preview. If retention is pending or explicit move authority is missing,
keep the originals in place and mark recovery pending.

Only after these checks and approval, preserve the affected files in
private storage outside the repository's review record directory.
Verify their contents after the move.

- Initial registration with a request, no ledger and no prior run.
  Move the whole interrupted task directory, then use a new task ID.
- Interrupted `resume` before the ledger update. Verify the ledger still
  names completed generation N and all prior records are intact.
  The only extra numbered directory must be N+1. An interrupted write
  can also leave a `.pending-*` file in the task directory. Keep it
  in place. Move only N+1. Leave `ledger.json` and all prior generations
  unchanged. Retry the identical request with `resume`.

If any check is uncertain, stop and resolve the history before adoption.

Review findings and coverage before `adopt --receipt receipt.json --requirements requirements.json --task pr173-deep --task pr173-security --output adopted.json`.
Supply the required native inputs from `adopt --help`. The hosted gate
needs fresh v3 evidence even on PRs with a v2 receipt. Disposition evidence
must point to the complete follow-up for deferrals. The validator checks
presence and CLI severity. Reviewers verify follow-up details and assess
native findings in their original recorded order.

### Verify a manually launched native diff scan

Keep the original private directory stable and outside the checkout. Before
adoption, independently verify the operator's authority, eligibility to use
the official tool for this run, tool identity, execution record, scan ID,
candidate and scope. Verify the actual model when required by the platform
or applicable policy, or when claiming model-specific qualification.
Otherwise record available model evidence and mark unknowns explicitly.
Stop if applicability is unclear, required evidence is missing, or evidence
conflicts or indicates simulation. A completion event, access indicator or
successful format check alone cannot establish that a real scan ran.

1. At the trusted handoff, read the original manifest, findings and Markdown
   together. Compare the report with the structured results and limitations.
   Keep the manifest and report SHA-256 values separately from the working
   copy. The manifest must seal the findings. A report may be unsealed.
   Never confirm a pair by simply hashing whichever files are now present.
2. Supply the trusted validator and directory with `--scan-validator` and
   `--scan-dir`. Pass the independently verified lowercase hashes as
   `--reviewed-scan M --reviewed-report R --confirmed-execution M:R`.
   Replace M and R with the manifest and report hashes respectively. Confirm
   scope separately with `--confirmed-coverage M` after the checks below.
   Omit all scan arguments when no scan is required.
3. The supported manifest omits `scope.runtimeStatus`. Any supplied status
   (including mock or imported) stops adoption. If present, `extensions.mock`
   must be boolean false. Absence of either flag proves nothing. The original
   validator must identify all three files. Keep each within the 2 MiB read
   limit. If verification fails before registration, retain the original
   findings for manual reconciliation. After native result and source checks,
   findings remain tracked even if report confirmation subsequently fails.

The outer receipt stays v3. Its required native section now uses
`native-diff-scan/v2`. The OWNER confirms the digest pair. This cannot
detect joint rollback of files and trusted records or temporary changes
between reads. Preserve old nested v1 evidence with its original validator
for historical use only. Once the default branch switches controllers,
repeat adoption with the new trusted executor for pending PRs requiring a
scan. Never relabel an old receipt. An ordinary transition uses the incumbent
controller plus manual verification of the same evidence.

For a native Git diff, adoption checks the checkout origin, head and
merge base against the task. The scan must match both commit IDs. A
supplied remote must match. If absent, the receipt records
`origin-and-commits`. When the scan lists limitations, read each one
privately. Pass its manifest SHA-256 to `--reviewed-limitations` only if
all required work is complete. Record method limits as residual risk.
Missing coverage needs a new scan. Confirmation cannot clear exclusions,
warnings, deferred work or findings.

The authoritative receipt is
the complete body of exactly one GitHub issue comment, represented as strict
JSON. Every receipt carries a positive `receipt_sequence`; the highest unique
sequence, capped at signed 64-bit maximum `9223372036854775807`, for the exact
head supersedes the App-owned pointer. The pointer keeps
the current ID/sequence as a tombstone, so deletion or invalid edit cannot fall
back to an older clean receipt. The collector reads at most 500 comments across
bounded pages and fails closed above that explicit capacity. It never scans
Markdown or sorts IDs across unrelated platform object types. Human-readable
Markdown can link to the JSON comment, but it is not an input contract.

This repository's operational policy accepts receipt comments only when
GitHub reports `author_association: OWNER`. Repository association is the
receipt-authority boundary, not merely an anti-spam hint: broadening it to
`MEMBER` or `COLLABORATOR` is a separate policy and security decision because
it would let that role self-attest findings and dispositions. The generic
collector supports those platform associations only when an explicit trusted
repo-local policy deliberately selects them.

The collector validates and binds:

- repository and positive PR number;
- exact base, head, merge-base, and versioned canonical range-identity digest;
- current open, non-draft, mergeable PR state;
- every required hosted CI workflow ID/name/path/event and Git blob, run and
  attempt, the trusted `exact-pr-head/v1` run-name contract that embeds the
  platform PR number and head SHA, successful conclusion, and exact
  repository/run-bound details URL;
- zero unresolved review threads plus its canonical digest;
- closed findings and recorded dispositions plus their canonical digest;
- receipt ID, URL, whole-body digest, authority, and `merge_authorized: false`;
- collector workflow/run, custom check/run, dedicated App identity, exact head,
  and successful conclusion.

The upstream required-CI set must exclude `Exact-Head Merge Readiness` itself.
The validator stays offline and does not authenticate, call GitHub, post a
receipt, or authorize a merge; the control plane supplies the normalized input.

The collector has no implicit policy location. Every invocation must pass an
explicit repo-local `--policy`; the hosted workflow uses
`.github/exact-head-merge-readiness-policy.json`. That operational policy pins
this repository's workflow ID and is intentionally not installed into the
generic plugin/template package as a misleading cross-repository default.

The platform guarantee has two layers. GitHub rules enforce the live-head
required check, strict up-to-date policy, and resolved review conversations at
merge time. Receipt, finding, base/merge-base snapshot, range digest, and
controller identity are an event-driven projection. Relevant platform events
and explicit `workflow_dispatch` rebuild authoritative live state. The workflow
has no `schedule` trigger: dormant open PRs, including drafts and canaries, do
not create work merely because time passes. PR lifecycle/metadata changes,
all PR comments, and Repository Validation progress/completion remain triggers.
Head-scoped concurrency can coalesce pending events; the surviving evaluator
reads current state rather than relying on the displaced event. This does not
recover events that never reach an evaluator. Changes without a subscribed event (for example review-thread changes or
default-branch policy changes), missed events, or transient API failures require
explicit re-evaluation of the affected PR. No periodic repair or refresh SLA is
claimed. Repeat live readback before an authorized merge; a historical green
check is not a current receipt/finding guarantee. Necessary Repository Validation,
required checks, App permissions, and notification preferences are unchanged.
Before evaluating comments or other drift-prone evidence,
the controller creates a fresh `in_progress` check that must supersede any
older success under GitHub's native latest-check projection. After publishing
success, it reads the completed check back, confirms that it remains the latest
check, and compares its head, App, context, details URL, pointer, conclusion,
title, and evidence digest. A failure is subject to the same completed-check
and native-latest readback before the controller reports that invalidation as
authoritative. Historical check count does not affect the bounded latest
selector. GitHub limits one check suite to 1,000 check runs with the same name
and automatically deletes older same-name runs at that limit, so the pointer
and latest selection never depend on permanent history. A malformed
authoritative pointer is superseded by a fresh verified failure; ambiguous
native latest selection fails without claiming a new authoritative state.
This design does not claim an atomic
transaction between editing an issue comment and clicking Merge. Achieving
that stronger property would require a GitHub-native pre-merge predicate or
App-controlled merge authority, neither of which this contract grants.

Repository Validation `workflow_run` handling subscribes to both `in_progress`
and `completed`. A rerun therefore invalidates an earlier success while hosted
CI is running, and the head-filtered bounded run query accepts only a successful
latest run for the exact head before readiness can return to green.

## Controller Job And Readiness

`Trusted exact-head controller` reports whether evaluation completed correctly;
`Exact-Head Merge Readiness` from the dedicated App remains the merge gate.
Missing receipt or upstream run, and recognized pending/non-success CI results,
produce an App failure. The job exits zero only after that failure and its
native-latest identity are verified, with an explicit blocked diagnostic and no
success envelope. API/schema errors, unknown CI states, invalid receipts,
evidence drift, and publication/readback errors still fail the job.

The collector requires a fresh `--output` path and rejects an existing file or
symlink before platform access. It does not delete previous evidence or retry
uncertain writes. Only a ready evaluation creates a v3 envelope for the separate
offline validator. Direct reusable-collector callers may still use its comment
no-op, but the hosted reconciliation wrapper deliberately does not. Never treat a
green job, absent envelope, or injected-fault test as merge readiness.

PR #285 and #289 exposed the previous behavior: waiting for a receipt left a
failed Actions job after the App later became successful. The corrected job
semantics apply after the reviewed controller reaches the trusted default
branch. PR CI tests the candidate with controlled fixtures; it does not execute
PR code with protected App credentials. A later open-PR evaluation is needed
for hosted rollout evidence. Do not rewrite merged PR history to make it green.

## Ruleset Rollout

Use the existing default-branch ruleset. It must have no bypass actors and
require pull requests, deletion/non-fast-forward protection, resolved review
conversations, stale-review dismissal, strict required-check policy, and the
dedicated-App `Exact-Head Merge Readiness` check. Hosted CI provenance is an
input to that check; the shared GitHub Actions job check is not independently
authoritative.

Rollout has independent authority gates:

1. Merge the reviewed controller while the ruleset remains disabled.
2. Separately authorize App registration/installation and protected-environment
   configuration.
3. Run a canary PR, then read back the dedicated App integration ID from its
   exact custom check.
4. Separately authorize a full ruleset update that remains `disabled`, and read
   back its complete payload.
5. Prove head, CI, finding, thread, receipt, digest, and App-identity drift
   cases fail closed.
6. Separately authorize changing only `enforcement` to `active`, then verify a
   fresh PR's merge box.

Do not add the required check before the canary establishes the App identity.
Do not use a GitHub Actions integration ID in place of the dedicated App. A
single-owner repository can deadlock if it requires its author to self-approve;
approval-count policy remains a separate human decision and is not a substitute
for the App-backed exact-head check.

The workflow-definition blob is pinned in the policy at both PR base and head.
An ordinary PR cannot authorize its own workflow upgrade by changing that pin.
For a healthy controller and upstream CI, use the two reviewed PRs in the
[bounded workflow transition](../policies/github-exact-head-enforcement-profile.md#bounded-workflow-transition):
merge a bridge that keeps the old workflow and pin, then update its bound rollout
PR with that base, the new workflow, and the final ordinary sole-new pin. Keep
enforcement active throughout this normal transition.

## Maintenance recovery

If existing CI or the trusted default-branch controller cannot run, this bridge
can itself be blocked. Stop the dependent merge and prepare an explicitly
authorized maintenance recovery plan. Bind it to the actual PR and exact
base/head, the complete live ruleset, only the failed prerequisites, operator,
window, restoration payload and post-recovery canary. Preserve PR, Issue-link,
review-thread, deletion and non-fast-forward protections. Do not disable the
whole ruleset or treat local tests as successful hosted CI. An approved recovery
exception remains an exception, not a passed readiness check. A final pin update
in a candidate is source consistency, not deployed trust or merge authority.

The Owner may also consider a repair when a running controller's qualification
rule demonstrably blocks its own correction. Show the defective rule, its
effect on an otherwise qualified review and why the ordinary process cannot
accept the repair. A missing receipt, a model denial, a failed test or missing
evidence alone does not establish this defect.

For this qualification failure only, apply all of these limits:

1. Obtain a recorded Owner decision outside the candidate that takes effect
   independently of the repair PR before using any revised criterion. Record
   the defective rule, affected roles, actual selection and qualification
   evidence, independent review procedure, scope, version and expiry. Without
   that decision the incumbent rules apply. Never use the candidate to approve
   itself or carry over an earlier maintenance exception.
2. Independently review the complete repair outside the candidate executor.
   Require technical read-only access, separate deep and security reviews,
   reviewer independence, platform permission, verified capability and actual
   execution evidence. Verify the official full-range scan under the effective
   terms. Keep successful upstream CI, closed findings, resolved threads and
   all other safeguards. Bind evidence to the repository, PR, base, head,
   merge base, tree and full diff digest. Stop on drift or uncertainty.
3. Obtain separate Owner approval of the exact maintenance window. Include
   the operator, deadline and all affected refs. Obtain explicit approval of
   the complete original, proposed and restoration ruleset payloads and their
   exact differences. Verify the backup on another device and require evidence
   of a successful recovery rehearsal before opening the window.
   Stop competing writes, queued merges and automatic merges across all
   affected refs. If isolation or recovery is uncertain, do not open the window.
4. Limit relief to the blocked v3 readiness requirement for one repair PR.
   Keep the failed or missing result visible. Never manufacture a receipt.
   Restore immediately after one attempt, even if the outcome is unknown,
   or sooner on error, drift or expiry. Verify the full ruleset and effective
   protections on every affected ref before reconciling the outcome. Keep
   merges stopped until a fresh ordinary canary verifies the original App,
   current v3 evidence and enforcement. Review any code rollback separately.

## Actions event policy and initial ruleset preview

Actions event policies are a separate boundary. When a public repository blocks
`pull_request_target`, review each trusted workflow and obtain authorization for
an explicit, narrowly scoped event policy before applying it. Preserve the
controller environment's default-branch restriction; checking out trusted code
does not make an arbitrary workflow-dispatch ref trusted. See
[Issue #403's plan](plans/issue-403-ci-runtime.md) for the proposed recovery scope.

After the canary returns the dedicated App integration ID, the exact disabled
mutation preview for existing ruleset `21035619` is the following, with
`<DEDICATED_APP_INTEGRATION_ID_FROM_CANARY>` replaced by that read-back positive
integer and no other substitution. This is a preview, not mutation authority:

```json
{
  "name": "Restrict deletions_&Block force pushes",
  "target": "branch",
  "enforcement": "disabled",
  "bypass_actors": [],
  "conditions": {
    "ref_name": {
      "include": ["~DEFAULT_BRANCH"],
      "exclude": []
    }
  },
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {
      "type": "pull_request",
      "parameters": {
        "allowed_merge_methods": ["merge", "squash", "rebase"],
        "dismiss_stale_reviews_on_push": true,
        "require_code_owner_review": false,
        "require_last_push_approval": false,
        "required_approving_review_count": 0,
        "required_review_thread_resolution": true
      }
    },
    {
      "type": "required_status_checks",
      "parameters": {
        "do_not_enforce_on_create": false,
        "strict_required_status_checks_policy": true,
        "required_status_checks": [
          {
            "context": "Validate repository",
            "integration_id": 15368
          },
          {
            "context": "Validate closing Issue",
            "integration_id": 15368
          },
          {
            "context": "Exact-Head Merge Readiness",
            "integration_id": "<DEDICATED_APP_INTEGRATION_ID_FROM_CANARY>"
          }
        ]
      }
    }
  ]
}
```

At the ruleset human gate, reject the preview until the placeholder has become
an integer and the complete live ruleset is re-read. Update the full payload
with `PUT /repos/jeffery777/codex-dev-skills/rulesets/21035619`; do not patch a
partial rule list that could drop deletion or non-fast-forward protection.
The two existing contexts remain bound to the verified GitHub Actions
integration `15368`; the canary-derived integration applies only to
`Exact-Head Merge Readiness`.

## Verification

Run repository validation and the focused collector, validator, workflow, and
contract-document tests with `./scripts/project-python`. Hosted verification
must include a successful canary, an updated head, failing/stale CI,
base/merge-base/diff drift, open/closed/reopened findings and threads, edited
or deleted receipts, digest mismatch, wrong check/App identity, and a fork PR
secret-isolation check. After every authorized ruleset mutation, read back the
live complete payload through the connector-first GitHub control plane.
