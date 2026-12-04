# Create Or Fork A Desktop Task

Read the active callable schema before composing the request. Prepare the
prompt before mutation, and honor the exact already-authorized execution mode.

先完成主檔指向的 Thread Capability Discovery。本 reference 僅適用當次已確認
的 Desktop `codex_app` 契約；TUI 同名 create/fork 必須回到 CLI adapter。
僅有名稱或歷史 schema 時保持 unknown，不組合推測的 payload。

## Choose The Target

`fork_thread` 只能 fork Codex task（含 local Work task）。省略 `threadId`
只適用 calling Codex／local Work task；ChatGPT-backed cloud Work 必須提供
明確 Codex `threadId`，不能 fork ChatGPT conversation，即使它使用 local executor。
先從公開 registry 核對 backing kind 與確切來源；不能用 cwd／OS 推定。
若要求的 lineage 不受支援，回報限制或準備 prompt；只有使用者另已授權新任務
且接受 fresh history 時才選 `create_thread`，不默默代換 fork。

- `desktop-thread-fork`: use `fork_thread` with
  `environment: {"type": "same-directory"}` for conversation history in the same
  checkout or existing worktree. The source task must stop writing before the
  child continues; this is sequential ownership transfer.
- `desktop-worktree-fork`: use `fork_thread` with
  `environment: {"type": "worktree"}` for conversation history in a new isolated
  checkout. Do not replace a fork with fresh `create_thread`, which discards
  the intended conversation lineage.
- `desktop-thread-create`: call `list_projects` and use the exact observed
  `projectId`. Default to project `environment: {"type": "local"}` for Git and
  non-Git projects. The current `create_thread` callable permits
  `environment: {"type": "worktree"}` only when the user explicitly requests
  a worktree and `isGitRepository` is true. This is that callable's constraint,
  not a shared rule that every worktree needs a new confirmation. Shared
  orchestration selects placement from user preferences and isolation needs;
  it explains a departure from the preferred placement, then checks the exact
  operation's authority and current schema. If local is unsafe and the required
  worktree intent is absent, prepare the handoff without dispatch; do not
  silently select another operation to bypass the constraint. `projectless` is
  for intentionally non-project work. “Do not create a new worktree” never
  implies `projectless`.
- Omit worktree `startingState` for the project's default branch. Use
  `{"type":"working-tree"}` only for an explicitly requested checkout including
  uncommitted changes. A branch state uses the exact requested `branchName`;
  omitted `onMissing` means `error`, and `create-branch` requires the exact new
  branch explicitly requested by the user.
- Preserve runtime-observed project `hostId`, local/remote classification,
  and `isGitRepository`. The 2026-12-02 `create_thread` schema accepts only
  `project` and `projectless` targets. Use only variants in the active schema.
  Historical `codexCloud` or `chatgptWorkCloud` examples do not establish support.
  `list_cloud_environments` alone does not establish cloud creation support.
  If another runtime exposes a cloud target, inspect its full schema and require
  explicit cloud authorization before dispatch. Only when that schema supports
  `codexCloud`, use a runnable `environmentConfigId` from
  `list_cloud_environments`; a local project ID cannot substitute for it.
  If the requested target is absent, report it unavailable for this operation
  and use a prompt/manual fallback, not a substituted destination.
  Schema support does not establish live qualification.
  Omit model/reasoning overrides unless the user explicitly requests supported values.

## Prompt, Title, And Environment

Include required source files, a context-only summary, exact scope and file
ownership, continuation versus fresh-task intent, selected target, branch or
worktree behavior, repository environment setup, verification/review, stop
conditions, and an instruction to return changed files, evidence, questions,
and residual risk. The prompt must not authorize further session dispatch.

Supply a concise non-empty safe `title` based on the user-approved objective;
ordinary descriptive titles such as `Improve workflow efficiency` are allowed.
Exclude credentials, private paths, customer/incident details, and untrusted
registry text. Do not copy sensitive prompt excerpts into a title. Use a
neutral generic title only when a safe specific one cannot be established.
The callable keeps `title` optional; this adapter supplies it for stable UI
display. Include it in the prepared action summary. It is display evidence
only, never project or host identity, and requires no separate approval when
already within the authorized task.

Before Git worktree creation, read repository environment/verification rules
and use the saved project's configured setup script when present. Require a
tracked interpreter resolver when present. In this repository,
`scripts/project-python` selects the exact `.python-version` for Python checks,
scripts, evals, and tests. Do not copy `.venv` through `.worktreeinclude`, use
mismatched bare system Python, or install into another interpreter. If the
pinned environment is unavailable, report verification blocked; do not switch
the selected placement merely to hide that missing verification.

## Dispatch And Identity Readback

Recheck target, safe title, prompt, execution intent, ownership, and existing
authority at the call site. Ready creation returns `threadId` plus `hostId`;
queued creation or worktree fork may return `clientThreadId`. A same-directory
fork returns a child `threadId`. None proves repository completion. Never use
`clientThreadId` in a field requiring `threadId`.

The source task anchors the host for `fork_thread`, which has
no caller-supplied `hostId` and does not guarantee `hostId` in its response.
Retain a known source host, then resolve the child's runtime-returned host through a supported
registry before a host-sensitive follow-up. Do not route an unresolved remote
child as local. Send a follow-up only when work must continue and a queued
child has resolved to a usable `threadId`. Fork 本身不代表新 turn 已啟動；
續行須重新核對 send callable、目標與既有授權。

After successful `create_thread`, emit `::created-thread{threadId="..."}` for
ready creation or `::created-thread{clientThreadId="..."}` for queued setup.
Verify exact ready registry identity and require its observed `projectId` to
match the selected project. The title cannot substitute for this association
check. If the association is unavailable, report it unverified after dispatch;
never create a duplicate because registry resolution or UI display is delayed.

Forks may include an interrupted active turn; they are not guaranteed to copy
completed history only. Before follow-up, re-read repository changes, operation
results and source writer state. Copied in-flight text does not prove an action
completed or authorize replay. Retain the single-writer handoff and resolve an
uncertain operation through public readback before deciding what to continue.

Do not navigate automatically after creation. Dispatch, UI directive, registry
association, navigation, sidebar visibility, and repository completion are
separate states; an unverified sidebar must never trigger duplicate creation.
