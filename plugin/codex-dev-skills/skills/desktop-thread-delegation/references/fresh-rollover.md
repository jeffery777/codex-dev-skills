# Fresh Desktop Rollover

Read with [create/fork mechanics](create-fork.md) only when shared context
health selected `prepare-fresh-rollover` for the same repository and objective.
Validate a complete canonical checkpoint, digest, lineage/idempotency, material
progress, one destination writer, and confirmed source stop-writing.

Use fresh `create_thread` with a checkpoint-only prompt; neither same-directory
nor worktree `fork_thread` is a substitute because forks retain conversation
history, possibly including an interrupted active turn. Use the exact already
selected project and the placement selected by shared orchestration under the
current callable. For local, the clean saved checkout must already match the
checkpoint branch/HEAD and have exclusive ownership; do not pass `startingState`
or silently switch branches to force a match. For an explicitly requested
worktree, set `startingState` to
`{"type":"branch","branchName":"<checkpoint-branch>","onMissing":"error"}`.
Never omit this state for a worktree rollover or substitute the default project
branch for the checkpoint. If neither placement meets these checks, reground
or return the prepared prompt without dispatch.

For ordered projects include the full project_plan in the checkpoint-only
brief with its checkpoint digest binding. Apply Ordered project handoffs
before dispatch and acceptance. Compare the independently located plan and
record both digests, actual recipient, responsibility and reporting duties.

Apply Recipient verification from the shared context policy. Check the
receiving turn's model and reasoning effort against required values through
supported readback. A project default or ready thread ID cannot prove them.
If required evidence is unavailable, keep acceptance pending and do not
dispatch a replacement. A preference alone does not block acceptance.

After dispatch, the source performs no further repository writes and the
destination's ownership remains pending. Its first actions are read-only
`git branch --show-current` and `git rev-parse HEAD` checks against the
checkpoint. Recheck the repository, worktree status, scope and active owners.
Record the destination ID, digest, verified revision and next packet in the
receiving task and confirm acceptance. Only an exact match activates it as the sole writer
and successor Orchestrator. A queued ID or successful creation is insufficient. A mismatch
stops at a human gate and the source remains stopped. Exact replay never
creates a duplicate task.

If capability or validation is unavailable before dispatch, reground the source
or return the prepared prompt. Do not claim task creation, ownership transfer,
or completion without evidence. After uncertain dispatch, resolve identity
through supported observation before any new dispatch.
