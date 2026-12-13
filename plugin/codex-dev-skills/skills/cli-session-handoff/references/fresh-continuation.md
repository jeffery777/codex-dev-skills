# Fresh Non-Interactive Continuation

Read together with [non-interactive execution](non-interactive.md) only after
shared orchestration selects `prepare-fresh-rollover` from a valid
`loop-context-continuity/v1` assessment.

This phase supports only clean-worktree, non-interactive CLI execution for
the same repository and objective. Start a new `codex exec --json` session;
do not resume or fork conversation history.

For a task-boundary handoff, require the `fresh-orchestrator` route.
For `independent-session-worker`, compose a bounded task brief and use
`start` without `continuity_assessment`. The worker reports to the current
owner. Never pass a worker assessment to `fresh-continuation`.
The successor must validate the checkpoint and assigned scope read-only before
acceptance. The parent retains integration for an isolated clone.

Apply Recipient verification from the shared context policy. A CLI request
or session ID alone cannot verify model and reasoning effort. If a required
value cannot be checked before writes, keep the task with the current owner
before dispatch. An isolated clone still requires parent verification.
After an uncertain start, reconcile the original ledger entry before recovery.

For an ordered project, follow Ordered project handoffs before dispatch and
acceptance. The CLI appends the full project_plan as data and checks the
combined prompt. The caller and recipient must separately compare the
independent source. The CLI cannot attest to its provenance or grant writes.

Append the canonical checkpoint as data with its SHA-256 and stable rollover
ID. Require one destination writer, confirmed source stop-writing, material
progress evidence, exact replay no-op, and no recursive handoff. The executor
matches checkpoint canonical host/path to `origin`, digest-binds clean worktree
state, and atomically updates one locked durable ledger indexed by both
rollover ID and checkpoint digest below the Git control directory before the
runtime call. Caller-supplied `seen_rollovers` is not the runtime idempotency
barrier. An exact request replay performs no second session call.

Dirty or interactive worktrees, incomplete checkpoints, missing capability,
or failed validation require manual/current-session continuation. Do not claim
automated transfer or success. Include rollover ID and checkpoint digest in
the operation result, retaining the originating session's completion duties.
