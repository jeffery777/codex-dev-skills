# Task Continuation Report

<!-- Include the selected next task, current evidence and limits. Omit empty
sections and irrelevant candidate rows. Reference valid durable sources rather
than reproducing the complete project history. -->

## Source Of Truth Read

- `<path>`

## Multi-stage continuity

- Verified plan source and revision: `<source and revision>`
- Full ordered project_plan: `<attach snapshot and compare both digests>`
- First unfinished stage, next packet and reason: `<id, action, why or unblock condition>`
- Acceptance: `<actual recipient, revision, responsibilities and reporting duties>`

Keep every stage visible. Expand only the assigned packet. Verify live
authority independently. A worker cannot assume project ownership.

## Current State Facts

- `<verified-fact>`

## Inferences And Uncertainty

- `<inference-or-unknown>`

## Candidate Tasks

| Task | Status | Risk | Notes |
| --- | --- | --- | --- |
| `<task-id>` | `<planned | ready | in_progress | blocked | reviewing | done | accepted | cancelled | unknown>` | `<low | medium | high>` | `<include blocker kind such as safety when applicable>` |

## User Report

Report the outcome and evidence directly to the user. If the agreed objective
is complete, state completion and omit the next task. Otherwise identify the
remaining work and recommend the next action with a reason.

## Recommended Next Task

- Task: `<task-id>`
- Objective: `<bounded-objective>`
- Execution mode: `<continue-current-session | shared-subagent | new-session-prompt | cli-session-handoff | desktop-task-handoff | stop-for-human-gate>`; use `cli-session-handoff` only after exact authorization and runtime validation, otherwise describe the CLI fallback as a prompt, task brief, continuation prompt, or sequential execution path.
- Reason: `<why-this-is-the-smallest-safe-next-task>`

## Required Context For Next Agent

- Source-of-truth files to read first:
  - `<path>`
- Current task summary:
  - `<context-only-summary>`

## Verification And Gates

- Verification:
  - `<command>`
- Review primitive:
  - `<code-review | docs-review | code-review-deep | none>`
- Formal gate:
  - `<code-review-gate | docs-review-gate | none>`
- Formal gate trigger:
  - `<commit readiness | PR readiness | merge readiness | explicit repo-policy blocking decision | none>`
- Human gate:
  - Required: `<true | false>`
  - Reason: `<reason-if-required>`
  - Decision needed: `<question-and-affected-work>`
  - Options: `<feasible-options-and-effects>`
  - Recommendation: `<preferred-option-and-why>`

## Residual Risk

- `<risk>`
