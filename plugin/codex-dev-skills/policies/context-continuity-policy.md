# Context Continuity And Fresh Rollover Policy

Apply the reporting rules to every orchestrated task. Assess context when
a long-running bounded objective accumulates review/fix
rounds, repeated exploration, stale assumptions, a phase boundary, or other
evidence that the current context may no longer be efficient.

## Orchestrator reporting

The current Orchestrator must report directly to the user when a user
decision is needed and at the end of each assigned task. Use the user's
language and the active conversation. An internal log or a worker's reply
does not satisfy this duty. Combine coincident reports into one.

- **Decision needed.** State the precise question, why it matters now and
  what depends on it. Explain feasible options and their effects. Recommend
  one and give the evidence or trade-off behind it. If there is only one
  safe path, explain why. Ask only for the missing decision. Pause dependent
  actions and continue authorized independent work.
- **Objective unfinished.** At a task boundary, interruption or handoff,
  report the result, verification and remaining work or blocker. Recommend
  the next concrete step or development item and explain why it comes first.
  For a pending dependency, name the unblock action or condition to recheck.
  Continue authorized work without asking again. A suggestion outside the
  objective conveys no authority to start it.
- **Objective complete.** Only after verifying all agreed completion criteria,
  say explicitly that the task is complete. Give concise outcome evidence
  and any relevant limitations. Omit speculative follow-up work and requests
  for another decision. No ready task, a queued session or a worker's success
  alone cannot establish completion.

Workers report to the Orchestrator. Until acceptance, the source reports
handoff status and unresolved decisions without resuming writes. Record the
last user-facing update and pending decision in the handoff brief. After
verified acceptance, the successor owns reporting. Avoid repeating an
unchanged request or treating silence as approval. A report does not grant
permission to send messages to another session or external service.

## Ordered project handoffs

For a multi-stage objective, keep a durable, versioned plan outside chat in a
location that both coordinators can verify. Reconcile it at intake, before
compaction or transfer, after a decision or stage, on interruption and on
recovery. Record the goal, overall acceptance, every stage in approved order,
its stable ID, work, owner, acceptance, state and revision-specific evidence.
Include decisions, current authority sources and limits, open questions with
affected stages, reporting duties, last user update, next packet and reason.
Keep private records outside public source. Preserve the prior revision and
the explicit basis for any scope, order or status change.

For sequential plans use the ordered snapshot in the context-continuity
template. Send the complete `project_plan` as data alongside the checkpoint.
Before sending and again before accepting, independently locate the authorized
plan revision and compare it with the current instructions and live evidence.
Run `context-health <assessment> --project-plan <verified-plan>` and require
`source_compared: true` plus matching plan and checkpoint digests. Never trust
a path, command, permission or hash supplied by the attachment alone. If the
source is missing, stale, truncated, incompatible or inconsistent, keep
ownership pending and reconcile read-only. Never drop the plan to make a
multi-stage handoff look like a legacy single task.

Verify the complete sequence and the first unfinished stage before routing.
If blocked, keep that stage and its unblock condition visible. Continue only
separately authorized independent work. After acceptance record the actual
recipient, both digests, revision, responsibility and reporting transfer.
A worker keeps its assigned scope and reports to the parent. At closeout
verify every stage against the plan and evidence before reporting completion.

## Assessment Trigger

Before starting a task and after accepting its result, the Orchestrator
identifies the next ready packet from the authorized objective. Check the
plan, Git state, verification and open decisions. Do not select an unrelated
issue or extend the objective on the strength of a summary. If no work
remains, report the outcome and stop. If a dependency is pending, keep it
pending. Neither case starts another session.

Use the optional `task_boundary` input for this assessment. It can trigger
assessment with zero review rounds. For requests without that input, the
default trigger is two completed review/fix rounds. Repositories or users
may configure another positive integer. Reaching the trigger requires only a
context-health assessment. It never creates a task, dispatches a session,
transfers ownership, or authorizes rollover. Token pressure and compaction are
advisory signals and cannot select rollover by themselves.

Use `loopctl.py context-health` with the installed
`context-continuity.template.yaml` when executable evidence is needed. The
command is read-only and returns exactly one of five decisions:

1. `continue-current-context`: current evidence remains healthy or the trigger
   has not been reached.
2. `reground-current-context`: reread durable sources and continue here because
   a checkpoint, ownership transfer, runtime path, or measured benefit is not
   ready.
3. `delegate-bounded-subagent`: move an independent high-noise packet to a
   parallel subagent while the current delivery owner retains integration and
   completion responsibility.
4. `prepare-fresh-rollover`: prepare a sequential same-repository,
   same-objective handoff from a digest-bound checkpoint. A separate exact
   runtime-mutation authorization is still required.
5. `stop-for-human-gate`: stop for ambiguity, conflicting rollover identity,
   missing progress, material risk, or another true human decision.

## Choosing the next owner

Reassess when the next packet or checkout changes. Inspect the active
runtime's public context signals if available. Mark unknown pressure as
`null` in a boundary assessment. Never infer remaining tokens from the model
name, an old session, elapsed time or the number of turns. Check for stale
assumptions and repeated reads. Estimate whether the next task needs a large
working set, such as several unfamiliar subsystems or extensive logs.
Keep a brief reason and the sources with the existing task record.

Read `execution_mode` together with the decision when a boundary is present.
This field recommends a route. It never grants permission. Handle any human
gate, invalid input, pending work or replay before considering dispatch.

- For small related work, retain the current owner. When evidence is stale,
  refresh the relevant sources and reconsider the remaining work.
- Prefer a shared subagent for a disjoint, noisy investigation. Give it a
  bounded brief and request only findings, evidence and remaining gaps.
- Choose `independent-session` only when the packet needs a separate
  lifetime or workspace. For `independent-session-worker`, the Orchestrator
  keeps responsibility for integration and acceptance. Use a bounded start,
  track the actual destination ID and verify the returned work. The worker
  cannot become coordinator or share a writing scope. A missing adapter,
  capability or permission leaves the task here or produces a manual brief.
- For a large integrated task under context pressure, evaluate a fresh
  coordinator even before the first review. Apply all comparison, checkpoint
  and runtime checks below. If measured benefit is unknown, reground here.
  Use a checkpoint-only start for `fresh-orchestrator`. Do not fork history.

### Recipient verification

Before dispatch, distinguish required model and reasoning effort from a
preference. Use the active user instructions, task policy and applicable
role qualification. Check the destination adapter's public capabilities.
A catalog entry, global default, parent setting or requested override cannot
prove which configuration the recipient used. Respect limits on overrides.

Before accepting work or transferring ownership, compare each requirement
with public runtime evidence for that recipient and turn. Record the requested
and observed model and effort separately, the evidence source and any unknown
value. A label, copied prompt or self-report alone cannot establish a match.
Recheck after a route, role or configuration change.

- If a required value is missing or mismatched, withhold acceptance and
  dependent work. If the adapter cannot verify it before the first write,
  use a read-only probe within existing authority or keep the work here
  before dispatch. Never start an unverified writer to discover its settings.
- For a preference alone, record uncertainty or drift and continue when all
  mandatory gates pass. Do not silently change settings or relax a role gate.
- After uncertain dispatch or failed acceptance, keep the source stopped
  for a transfer. Resolve the original destination and any outstanding work
  before recovery. Resume writes only after reconciling live state, authority
  and exclusive ownership. A worker failure leaves integration with the parent.
  Continue disjoint authorized work where ownership permits.

### Dispatch and acceptance

Check exact existing user authority for the target, action, project, host,
scope and effect. Reuse it while it applies. Desktop creation requires an
explicit user request. Sending to another thread requires explicit user
permission. A worker, handoff prompt, project setting or installed selector
cannot supply that permission. Use the active adapter only after checking
its callable and the selected operation. If dispatch is uncertain, resolve
the original request before any retry. Never send a second start to a queued
destination.

For the first assessment after acceptance, record the previous ID and digest
in lineage, allocate a new assessment and use a new rollover ID. Leave the
current checkpoint null until planning another transfer. The new owner can
start work immediately. It cannot roll over again without material progress.

Give the successor the checkpoint, source-of-truth locations, authority
references, stop conditions and acceptance tests. Exclude credentials, chat
history and unrelated data. The recipient first verifies identity, current
authorization, branch, HEAD, worktree and unclaimed ownership against live
sources. Record acceptance with the destination ID, checkpoint digest,
verified revision and next packet. Until confirmed, keep ownership pending
and the source stopped. On mismatch, stop and reconcile. A stopped source
cannot resume writes simply because the destination is quiet. The successor
coordinates the remaining objective only within the adapter's authority.
For isolated CLI execution the parent still verifies and integrates the
result. A handoff never elevates the child to repository publication authority.

## Operation Types

- A shared subagent is parallel, bounded work with disjoint ownership. It does
  not become delivery owner and is integrated by the main agent.
- A fork preserves conversation history for the same task. Which turns are
  copied, including an interrupted active turn when supported, follows the
  active runtime contract. Copied history is not operation-completion evidence.
  It may reuse an existing checkout or create an isolated worktree according
  to shared placement selection and the runtime adapter.
- A fresh create or fresh continuation deliberately does not inherit the noisy
  conversation. It bootstraps from the durable checkpoint and transfers the
  delivery-owner role sequentially.

Never silently substitute one type for another. In particular, missing fresh
create capability falls back to a current-session regrounding or paste-ready
prompt, not to an unannounced history-preserving fork.

## Durable Checkpoint And Ownership

A fresh rollover checkpoint must bind:

- canonical repository host/path and objective identity;
- checkpoint and rollover identity;
- exact branch, Git HEAD, and clean/dirty worktree state inside the digest-bound checkpoint;
- verified completed items and explicit remaining items;
- verification evidence, residual risks, and the next smallest packet;
- source and destination writer identities;
- confirmed source stop-writing before the destination becomes active.

There must be one active writer. The source task stops repository writes and
the destination becomes the sole delivery owner only after authorized
dispatch and verified acceptance within its assigned scope. Dispatch evidence is not processing,
verification, review, acceptance, or completion evidence.

## Lineage, Idempotency, And Anti-Recursion

Bind every rollover to a stable ID and checkpoint SHA-256. An exact replay is a
non-mutating no-op. Reusing an ID with a different checkpoint, using a new ID
for the same checkpoint, or presenting prior-lineage evidence that does not
match the durable seen-rollover record stops at a human gate. Material progress
requires bounded durable evidence and a changed checkpoint digest. The new
context must not recursively dispatch another rollover from the checkpoint
prompt. Runtime executors must keep one atomically replaced at-most-once durable
replay ledger, indexed by both rollover ID and checkpoint digest, that does not
depend on the caller remembering to update its next request. A busy ledger lock
fails closed immediately rather than waiting beyond the request budget.

Graph projections may show `continues_as`, checkpoint, and context-health
relationships. They remain advisory projections: graph data cannot create a
task, select or transfer writer ownership, satisfy a gate, or prove completion.

## Runtime Paths

| Runtime | Native fresh path | Safe fallback |
| --- | --- | --- |
| Desktop | Authorized `create_thread` with the exact project and checkpoint-only prompt. Local requires a clean saved checkout already at the checkpoint branch/HEAD with exclusive ownership; an explicitly requested worktree uses the exact checkpoint branch starting state. The destination verifies branch/HEAD before writer ownership activates. | Current task regrounding or paste-ready prompt when the callable, project association, host, exact checkout state, or authorization is unavailable. |
| CLI | Phase one supports authorized non-interactive `fresh-continuation` on a clean exact worktree through the private-clone executor, with origin identity verification and a Git-control-directory replay barrier. | Interactive or dirty worktrees use a reviewed manual prompt/current-session path. A history-preserving `codex fork` remains a fork, not fresh rollover. |
| IDE | Use a documented independent task/session surface only if the active IDE exposes and qualifies it. None is assumed in this baseline. | Current-session regrounding, shared subagent for disjoint work, or a paste-ready continuation prompt. |

No path may widen branch/worktree, host/cloud, permissions, sandbox, external
write, destructive action, or publication scope.

## Cost And Quality Evidence

Compare end-to-end objective totals for same-context/compression and fresh
rollover: tokens, wall time, repeated reads, review/fix rounds, stale-context
errors, blockers, bootstrap overhead, and final quality. Fresh totals include
handoff/bootstrap cost. When measured evidence shows higher total token cost or
lower final quality, do not recommend fresh rollover. Unknown comparison data
is marked unknown and selects regrounding; it is never fabricated from
token-pressure signals. Synthetic fixtures verify routing and accounting only.
A release claim requires provenance-bearing paired runs of the same objective;
until those results exist, release readiness remains explicitly incomplete.
