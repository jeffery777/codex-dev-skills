# Release Readiness

Use this guide when maintainers prepare release or PR readiness evidence for this workflow pack or for a target repository using these skills.

This guide describes readiness checks only. It does not authorize commit, push, PR creation, publication, tag creation, merge, deploy, platform comments, or review submissions.

## When To Use

Use release readiness guidance when a bounded change is close to publication and the maintainer needs Codex to organize checks and handoff evidence before a human gate:

- a release notes draft or current release notes file needs to match the intended release scope;
- a tag or version candidate needs local verification before creation;
- a PR should be checked for docs, installer, catalog, and workflow alignment;
- a branch needs merge or release readiness evidence summarized for maintainers.

## Read First

Before preparing release readiness evidence, read the durable source of truth:

- `AGENTS.md`
- `README.md`
- `docs/roadmap.md`
- `docs/release-notes-v0.1.0.md` as historical release context, or the
  release-notes file matching the repository source/package version
- `catalog.yaml`
- `install.sh`
- relevant `skills/`, `templates/`, `workflows/`, and `policies/` files for the changed scope

Also inspect git state:

```bash
git status --short --branch
git log --oneline -10
```

## Readiness Checklist

Check these items before asking a maintainer to approve external writes:

- Scope is clear: changed files match the release or PR objective.
- Roadmap is current: completed public roadmap items are removed or updated without unrelated rewriting.
- Release notes match their role: historical release notes remain a point-in-time record, while the source/package-version candidate record matches the intended release scope.
- Installer state is aligned: `catalog.yaml`, `install.sh`, skills, templates, workflows, and README install groups agree.
- Plugin state is aligned when present: the package-local
  `plugin/codex-dev-skills/.codex-plugin/plugin.json`, the
  repo-scoped marketplace, catalog, installer version, and README agree; the
  marketplace resolves only to the narrow generated package; exact inventory,
  package parity, cache exclusion of checkout-local state, skill-relative shared-resource
  resolution, and filesystem/plugin duplicate prevention are tested.
- Runtime compatibility is labeled: shared, CLI, Desktop, and plugin-dependent behavior is not blurred.
- Human gates are explicit: commit, push, PR creation, tag, publish, merge, release, deploy, platform comments, and review submissions require exact approval.
- Review evidence exists: ordinary review primitives or formal gates were run at the stage that needs them.
- Verification is re-runnable: commands and skipped checks are listed with enough context for another maintainer.

## Release-State Contract

Apply `policies/release-state-contract.md` to every release-sensitive change:

- `catalog.yaml` is the canonical offline repository source/package version;
  `install.sh` and the package-local plugin manifest must match it.
- A matching release-notes file records candidate preparation. Issue, branch,
  test, review, merge-readiness, or candidate wording does not prove
  publication.
- GitHub Release metadata and the corresponding annotated tag are publication
  truth. Before mutation, preview the exact payload and check identity,
  conflicts, and transition safety. After each separately authorized mutation,
  read back the tag object, dereferenced commit, Release target, draft state,
  and prerelease state through the connector-first GitHub control plane.
- Active guidance must not carry a mutable current-publication or candidate
  pointer. Historical release notes remain point-in-time records and are not
  rewritten only because publication later occurred.
- Ordinary offline repository validation proves source/package parity and
  candidate structure. Its lexical assertions are bounded regression checks,
  not semantic review or Git-history attestation. It does not access GitHub or
  prove publication.

Release-sensitive review must classify those roles explicitly and must not
declare readiness only because tests pass.

## Historical Scope-Specific Readiness Records

The records below preserve point-in-time readiness expectations for earlier
release candidates and publications. They are not active current-version or
current-candidate pointers.

For the Issue #205 provider-neutral Merge Review candidate, require the final
complete range to bind exact base/head/merge-base identity, deterministic
offline validation, finding dispositions, and code/documentation coherence.
Report Content Review separately from Platform Enforcement. Prove that an
unconfigured provider does not require GitHub objects or falsely claim provider
verification, while this repository's explicitly selected GitHub profile keeps
its existing App/check/receipt/ruleset security properties. Treat this as a
pre-1.0 minor release because it changes the installed shared workflow
contract. Align catalog, installer, plugin manifest/package, release notes,
README, roadmap, templates, workflows, and tests. Merge, annotated tag,
provider Release publication, and deployment remain separate human gates.

v0.14.1 was published through PR #150. Its dated 2026-08-18 runtime evidence,
focused automation/thread/plugin/installer contract tests, plugin-validator
output, and confirmation that local Codex/ChatGPT memories or Computer History
were not adopted as repository evidence or Memory M1 state remain historical
release evidence.

For the v0.15.1 runtime-compatibility candidate, require point-in-time CLI
0.148.0 and Desktop callable evidence; focused non-interactive fork and Desktop
worktree-fork contract tests; connector-first GitHub policy tests; and
GitNexus hook coverage for `Bash`, `apply_patch`, exact checkout-root rejection,
separate worktree identity, and linked-worktree auto-refresh fail-closed
behavior. Confirm that a remote PR/MR merge is not described as a local index
mutation: the primary checkout must advance before its clean merged HEAD can be
refreshed. Treat this as a patch release because it is backward-compatible and
corrects or adds runtime adapter behavior without migration. Merge, annotated
tag `v0.15.1`, GitHub Release, and deployment remain separate explicit human
gates.

For the v0.16.0 GN-FU-01 candidate, require exact
`gitnexus-index-identity/v1` evidence for a clean qualified index and prove
that missing/old/malformed evidence, dirty tracked changes, untracked files,
ignored-content drift, detached state, wrong checkout/worktree, wrong branch or
HEAD, and tool/configuration drift cannot report exact freshness. Require
distinct primary-main, primary-branch, linked-worktree, and PR base/head aliases;
linked-worktree automatic refresh must remain unsupported. Confirm that a
remote merge alone does not advance local primary evidence. Run the focused
adapter/hook suites and `scripts/eval-gitnexus-index-lifecycle.py`, then align
catalog, installer, generated plugin package, v0.16.0 release notes, and version
contract tests. Merge, annotated tag `v0.16.0`, GitHub Release, and deployment
remain separate explicit human gates.

For the v0.16.1 Issue #159 patch candidate, require one validated `1..3600`
refresh budget to produce a single monotonic deadline before GitNexus
qualification. Prove deterministically that slow-but-valid qualification may
exceed the standalone 10-second default when it remains inside that refresh
budget, that qualification time reduces the controller's remaining budget,
and that no phase resets or extends the deadline. Reject invalid timeout values
before qualification; preserve the standalone qualification `1..300` limit,
stable `probe-deadline-expired` for detected absolute-budget expiry, the
distinct bounded-slice `refresh-timeout`, no-runner-on-preflight-expiry, circuit breaking,
and every v0.16.0 exact-identity/worktree/dirty/primary-main boundary. Align the
v0.16.1 package and release artifacts, then prove the released exact artifact
before one bounded Rocky Linux 9.8 requalification. Repository tests remain
fixture evidence; the external run is separate operational qualification
evidence and never completion or authorization authority.

For the v0.16.2 Issue #161 runtime-compatibility candidate, require dated CLI
0.149.0 and Desktop 26.818.22352 point-in-time evidence plus active callable
schema inspection. Prove that `codex agents` dashboard mutations retain exact
authorization, manual `codex queue` guidance accepts only a canonical UUID and
bounded nonsensitive message, and queue acceptance never becomes processing or
completion evidence. Keep the private-clone executor limited to `codex exec`
start/resume/fork and `codex doctor --json` diagnostic-only. For Desktop
`share_thread`, require explicit user intent, exact target and account/workspace
audience preview from public product context, user-confirmed complete-thread
review rather than recent/truncated/paginated reads alone, immutable snapshot
semantics, and separate ChatGPT data-controls revocation guidance. Confirm that removed skill
model delegation does not alter opt-in custom-agent profiles and that shared,
CLI, and Desktop layers remain independent. Align source/plugin package,
catalog, installer, README, roadmap, tests, and v0.16.2 release notes. Treat
v0.16.2 as a patch because it adds backward-compatible adapter and safety
guidance without migration or shared workflow contract changes.

Issue #174 / PR #173 published the Issue #171 / PR #172 Desktop Runtime Wrapper
V1 retirement as v0.18.0 at merge commit
`3b789e2f9749f2643b6fe75397d22f6e21a71ce2`. The annotated `v0.18.0` tag and
non-draft, non-prerelease GitHub Release bind that exact commit. The published
delta includes Issue #169 / PR #170 preparation, the later physical removal,
and the release-closure metadata, documentation, and contract-test slice. The
reviewed removal manifest, recovery baseline, wrapper-independent security
fixtures, and native authorization, identity, fail-closed, private-state,
external-write, and non-execution contracts remain the historical readiness
baseline. The repository has no deployment target or publish/deploy workflow;
deployment is therefore not applicable, and GitHub Release publication is not
deployment evidence.

Issue #175 / PR #176 published the v0.18.1 post-release state-coherence patch at
merge commit `b5cb03ae467222215f42c3081cad796ad3a2ecf3`. The annotated
`v0.18.1` tag and non-draft, non-prerelease GitHub Release bind that exact
commit. The patch aligns active README, roadmap, readiness, and Operational
Evidence continuation guidance with the published v0.18.0 state; adds exact
Issue #174, PR #173, tag, Release, and merge-SHA traceability; aligns catalog,
installer receipt, and the package-local plugin manifest at 0.18.1; and adds
contract coverage that prevents published/candidate drift. Historical
point-in-time v0.18.1 release-candidate notes remain unchanged. M1 remains
inactive and non-promotional, and M2, V3-C, and Memory activation remain behind
new evidence and explicit human decisions. v0.18.1 is a patch because it
corrects published guidance, traceability, metadata, and tests without changing
shared, CLI, Desktop, or Memory runtime contracts, installer logic, target
selection, installed payload behavior, or completion authority. The repository
has no deployment target or publish/deploy workflow; deployment is therefore
not applicable, and GitHub Release publication is not deployment evidence.

For the v0.17.0 Issue #165 context-continuity candidate, require the default
two-round threshold to trigger assessment only, with a configurable positive
value and no automatic task mutation. Prove all five decisions, strict durable
checkpoint completeness, same-repository/objective scope, single destination
writer, source stop-writing, lineage, exact replay no-op, conflicting replay
rejection, and anti-recursion without material progress. Keep parallel
subagents, history-preserving fork, and fresh create semantically distinct.
Require Desktop `create_thread` with documented capability and separate
authorization, CLI clean non-interactive `fresh-continuation`, dirty/interactive
manual fallback, and IDE no-control-surface fallback. Graph lineage must remain
advisory. The synthetic comparison must include end-to-end token totals with
bootstrap overhead, wall time, repeated reads, review/fix rounds, stale errors,
blockers, and quality; measured token shifting or lower quality must not qualify
fresh rollover. Synthetic fixtures prove only routing/accounting. Release also
requires provenance-bearing paired runs of the same objective, including raw
results, measurement method, quality rubric, bootstrap-inclusive tokens, wall
time, reads, rounds, stale errors, blockers, and final quality. The bounded
2026-08-22 pair in `docs/loops/issue-165/paired-run-evidence.md` satisfies that
empirical gate at feature commit `4d66efa0429d55b7c4ab8e6399387244684e8960`:
both conditions scored 8/8, while the fresh checkpoint condition used fewer
tokens, less wall time, and fewer reads. Its single-order/cache/generalization
limits remain explicit and it is not a universal performance claim. Align
policy, template, source/plugin package, catalog,
installer, README, roadmap, examples, migration/compatibility notes, tests,
evals, and v0.17.0 release notes. Treat this as a minor release because it adds
a public cross-runtime workflow contract and CLI operation. Require independent
review, fresh security diff scan, CI, and exact-head merge readiness before any
merge, annotated tag, or GitHub Release.

For the v0.17.1 Issue #167 documentation-coherence patch, require README and
the durable Operational Evidence continuation handoff to agree that V3-B,
Memory M0, and the default-disabled local/manual/CI-only SQLite/FTS5 M1
safety/conformance baseline are released. Prove that active next-task guidance
does not route work to completed Issue #147 or treat v0.13.0 as the current
baseline. Keep M1 explicitly inactive and non-promotional with no efficacy
claim; keep M2 and V3-C behind new evidence and explicit human decisions.
Historical release notes and completed Issue receipts remain point-in-time
records. Align catalog, installer, generated plugin manifest, README, roadmap,
tests, and v0.17.1 release notes. Treat this as a patch because it corrects
published guidance and durable continuation semantics without changing shared,
CLI, Desktop, Memory, or completion behavior. Require independent documentation
review, exact-head CI, and merge readiness before merge, annotated tag, or
GitHub Release.

For the v0.15.0 agent-orchestration and routing candidate, require profile
registry/digest validation for all eight opt-in profiles; deterministic cases
for routine Terra-medium, complex Terra-high, multi-trigger Sol-medium,
deep/security, and exceptional routing; installer and plugin parity; and
evidence that Terra-xhigh and Luna-max are not published defaults. Review the
delegation prompts for event-driven wait-for-any coordination, no unchanged
status polling, blocker-plus-final receipt reporting, ownership-based packet
boundaries, coupled implementation/test/docs ownership, and independent
code/security review. Confirm that existing `loop_v2a_` identities remain
stable and are documented as a routing-protocol namespace. Because `senior` is
an additive public tier and profile, treat v0.15.0 as a minor release. Merge,
tag, GitHub Release, and deployment remain separate explicit human gates.

For the v0.14.2 installer-backup isolation candidate, also require focused
isolated-root tests for skills, templates, and agent profiles; collision,
backup/replacement/restore failure, symlink/special-file/path-boundary, and
same-device fail-closed coverage; and evidence that no test touched an actual
user profile. Confirm that legacy discovery-root `*.bak` guidance is
dry-run-first and does not delete, move, or claim unknown data. The release
notes must remain a candidate until the exact PR head has passed review,
security-diff, and merge-readiness gates. Require evidence that successful
rollback restores the prior state, while restore-failure paths retain reported
recoverable locations instead of claiming unconditional atomicity or no partial
mutation. Require isolated tests showing that `install` and non-force `update`
validate their installer state/receipt boundary before changing selected
discovery targets, and that an unsafe boundary leaves those selected targets
unchanged. This must not be documented as a guarantee against disk-full,
hostile same-UID interference, or every runtime failure. Require the
fresh/forced permission contract and its custom-project readability impact to
be documented, plus verification that cooperating updates
share a canonical managed-state namespace; different state roots for one custom
target are not represented as lock isolation. Merge, tag, GitHub Release, and
deployment remain separate explicit human gates.
Require isolated tests for multiply-linked regular target files and receipts,
plus force-transaction sources and staged payloads, and read-only, immutable,
or append-only receipt preflight failure. The evidence must show selected
targets remain unchanged and must document only read-only link-count/flag
inspection with an explicit human remediation gate. Linux coverage must include
filesystem-flag ioctl failure (including unsupported-filesystem or special-ABI
cases) as fail closed, not an open/fstat-only fallback.

When a change includes the GitNexus adapter, also require evidence that:

- the GitNexus qualification evidence-bundle digest separately binds captured
  package/help/status/query observations without recording machine-local paths;
- caller-owned accepted entry, interpreter, and complete package-tree digests
  originate outside adapter self-report, are compared through descriptor-bound
  no-follow reads before executing the qualified CLI, and package drift is
  checked again at every use;
- the production runtime fingerprint separately binds exact CLI/runtime bytes,
  version, observed analyze flags, schema/capability policy, and symlink policy;
- the handshake is disabled by default and honestly reports `read_query` and
  all backend mutations unsupported;
- stale, dirty, missing, partial, unsupported, incompatible, corrupt, unknown, wrong-repo,
  unsafe-path, symlink, timeout, lock, and capability/version drift cases fail
  closed;
- clean exact freshness requires a strictly validated Codex-owned v1 identity
  sidecar binding repository/worktree/ref/HEAD, complete relevant content,
  GitNexus qualification, analyze configuration, metadata digest, and times;
- legacy metadata without that sidecar is advisory/stale, and dirty tracked,
  untracked, mixed, detached, ignored-content-drifted, or cross-worktree state
  cannot become exact from HEAD equality;
- fixture refresh uses only `analyze --index-only`, isolated `GITNEXUS_HOME`,
  offline environment, expected HEAD, and a pre-existing local-exclude guard;
- every refresh first acquires the deterministic fixed-OS-temp per-user lock
  for the canonical repository root before any optional instance lock; this is
  cooperative same-UID coordination, not distributed or hostile-process isolation;
- complete worktree state (including untracked and ignored paths), protected
  state, the complete local `.git` administrative tree, metadata schema, and
  indexed revision are unchanged or exactly as qualified;
- Git probes and refresh descendants ignore replacement refs and lazy fetch,
  use isolated system/global configuration, disable hooks/fsmonitor/untracked
  cache, and enforce timeout/output bounds;
- macOS arm64 live qualification and Linux portability-only evidence are labeled accurately;
- refresh entrypoints share one validated configured deadline across
  qualification, preflight, runner, and postconditions without changing the
  standalone qualification limit;
- rollback keeps the V2b no-backend path usable and does not delete or rewrite
  user repository state.

When a change includes V2c-B hooks, additionally require evidence that:

- only documented bounded `SessionStart` and `PostToolUse` input for `Bash` and
  `apply_patch` is consumed; transcripts, shell command strings, patches, and
  tool responses are not parsed;
- notify-only is the default and template installation performs no activation
  or config mutation;
- changed-HEAD notification remains honest about incomplete hook/tool coverage;
- auto-on-demand reaches only the existing V2c-A controller for a clean eligible
  state with exact identity, qualification, expected HEAD, secure fresh isolated
  home, and lock evidence;
- dirty, malformed, unavailable, unsafe, incompatible, and controller-failure
  cases preserve no-memory fallback and never claim a successful refresh;
- controller failure durably installs a repository-bound machine-local circuit
  breaker and subsequent hooks do not retry until explicit operator clearance;
- hook-created machine-local homes are not committed or automatically deleted,
  and rollback only disables/removes the hook definition;
- CLI/Desktop shared behavior and POSIX-only qualification limits are labeled.
- auto-on-demand qualification shares the configured refresh deadline, while
  notify-only qualification keeps the standalone limit.

When a change includes V2d-A operational evidence, additionally require
evidence that:

- every document has the exact `loop-operational-evidence/v0` envelope and the
  four false authority/completion/write/promotion invariants;
- duplicate keys, unknown fields, unsupported versions/enums, floats, size,
  depth, count, digest, identity, sequence, ownership, and reference failures
  reject offline;
- environment fields use the finite redacted allowlist and prohibited private
  values are omitted rather than hashed;
- typed artifact locators reject absolute/private paths, URLs, traversal, and
  kind/locator conflicts without dereferencing artifacts;
- secret, private-path, and raw-log rejections use generic non-echoing output;
- positive, negative, tamper, duplicate-key, unknown-field, synthetic
  assignment-secret, standalone-token, private-path, raw-log,
  invalid-reference, duplicate-document-id, and cross-record-mismatch
  fixtures remain synthetic and deterministic;
- references to ledger, route, worker, integration, memory, verification,
  review, Git, platform, or GitNexus artifacts cannot raise authority;
- no private PoC data, improvement lineage, projection runtime, hook,
  scheduler, controller, database, graph runtime, or automatic promotion was
  added.

When a change includes V2d-B improvement lineage or projections, additionally
require evidence that:

- V2d-A remains an exact independent five-kind contract with no migration or
  extension;
- every cross-family reference resolves by contract, kind, id, and digest;
- duplicate/conflicting improvement identity, missing or stale predecessors,
  cycle attempts, source/environment mismatch, and artifact mismatch reject;
- proposer, evaluator, independent verifier, and promoter ids remain
  structurally distinct without claiming identity authentication or authority;
- human and typed graph projections are byte-deterministic, source-derived,
  bounded, and reject mismatch/injection;
- the optional Obsidian profile is declarative, dependency-free, and
  non-mutating;
- all four false-authority invariants remain exact;
- no real records/projections, private store, vault sync, graph runtime,
  controller, or automatic promotion was added.

When a change includes V3-A evidence-to-proposal, also require evidence that:

- every proposal regenerates from complete validated V2d-A/B lineage;
- score components, ties, ranks, and duplicate suppression are deterministic;
- hypotheses and patch/branch/artifact/draft-PR intents are bounded
  description-only enums;
- proposal-only and false-authority/action fields remain exact;
- the independent human/platform promotion gate remains required and pending;
- the CLI performs no apply, Git, network, platform, artifact dereference, or
  external write;
- private evidence, host/user identity, credentials, PII, paths/config, and raw
  logs remain outside public Git;
- PlugMem, Mem0, external-memory adapters, V3-B execution, and V3-C automation
  are absent.

When a change includes V3-B isolated candidate evaluation, also require
evidence that:

- every result regenerates the selected V3-A proposal from complete validated
  V2d-A/B lineage;
- baseline/candidate observations use one fixed policy, identical scenarios,
  exact public environment equivalence, and bounded duration/resources;
- timeout, resource-bound, interruption, uncertainty, invalid baseline,
  mismatch, regression, and verifier failure cannot qualify;
- manual/CI and input-permutation replay produce identical canonical results;
- memory-off is complete by default and missing, partial, stale, untrusted,
  sensitive, conflicting, unsupported, or invalid context fails closed;
- optional accepted context comes only from the existing V2b production
  decision and cannot change policy, outcome, authority, completion, or
  promotion;
- packet-only and false-authority/action fields remain exact and the independent
  human/platform gate remains required and pending;
- the CLI performs no arbitrary candidate execution, apply, Git, network,
  platform, artifact dereference, external write, approval, or promotion;
- SQLite/FTS5, Memory M1/M2, PlugMem, Mem0, providers/MCP, automatic
  recall/write, V3-C, merge, release, deploy, and activation are absent;
- V3-B target release is v0.13.0 through Issue #143; Issue #147 / PR #148 bind
  the reviewed M0/M1 baseline to v0.14.0. M2 and V3-C targets remain TBD.

When a change includes Memory M0, also require evidence that:

- V2b/V2d/V3-A/V3-B production contracts and semantics are unchanged;
- caller-owned authority, eligibility, and trusted-time admission are separate
  from adapter/database/request/receipt data; standalone resealed requests and
  backdated time fail full-chain revalidation;
- applied/replay/failed receipts bind exact scope, idempotency, fingerprints,
  pre/post state, and atomicity without proving real M1 execution;
- V2b `delete` has only a logical-delete effect and physical purge is absent;
- memory-off is complete, default, and zero backend/filesystem touch;
- wrapper `memory-on` is not a new V3-B mode and compares safety/conformance
  only, with exact verifier assignment and a receipt bound to qualification id,
  fingerprints, V3-B tuple, safety, and execution evidence;
- valid reseal and cross-scope receipt replay cases reject, and security eval
  metrics are derived from observed outcomes rather than literals;
- schema/capability drift fails closed and no automatic migration/repair path
  exists;
- public/internal-only privacy and explicit state-root placement boundaries are
  preserved without encryption/shared-host claims;
- SQLite/FTS5 import/probe/backend, schema/database creation, persistence,
  providers/MCP, PlugMem/Mem0, automatic recall/write, and V3-C are absent;
- M0 is included in v0.14.0 without becoming a backend or activation path.

When a change includes the Issue #147 Memory M1 candidate, also require
evidence that:

- released V2b/V2d/V3/M0 production modules remain unchanged and memory-off
  performs zero adapter and filesystem touch;
- the only backend entrypoint is explicit local/manual/CI use and an explicit
  approved state root disjoint from the repository is mandatory;
- a fresh isolated temporary database proves the exact FTS5 tokenizer
  behavior and binds SQLite source/build, platform, schema, and adapter
  fingerprints before state adoption;
- existing schema and metadata match exactly; missing/drifted state rejects
  with no migration, repair, purge, backup, or restore route;
- queries are structured and bounded, SQL is parameterized, extension loading
  is disabled, and raw SQL/FTS/operator/tokenizer/ordering input rejects;
- repository, principal, namespace, revision, path, state-root, authority,
  eligibility, trusted time, idempotency, and receipt recovery are bound and
  independently revalidated;
- logical state and the original applied receipt commit atomically; exact
  replay is non-mutating; lock/timeout/fault/uncertainty never claims success;
- only public/internal non-sensitive synthetic data is used and no
  encryption, shared-host confidentiality, cross-host, or efficacy claim is
  made;
- deterministic evals claim safety/conformance only; Issue #147 / PR #148 bind
  the reviewed M1 baseline to v0.14.0 without authorizing activation or an
  efficacy claim.

## Suggested Verification

Run the repository hygiene check:

```bash
./scripts/validate-repo.sh
```

The zero-argument command remains the complete repository-check path: it runs
all structural checks, evals, focused unit groups, and the exact shard
inventory validator. The [shard manifest](../tests/test-shards.yaml) assigns
whole modules except for two installer modules that use individual case IDs.
The validator rejects symlinked test files and duplicate, missing, or unknown
selectors. See the [verification reference](guides/workflow-reference.md#verification-reference)
for case updates and fixture checks.

For local development, first run exact focused modules, then every affected
shard selected from changed paths and dependency evidence:

```bash
./scripts/project-python scripts/test-shards.py list
./scripts/project-python scripts/test-shards.py run <affected-shard>
./scripts/validate-repo.sh --skip-unit-tests
```

GitNexus impact analysis may contribute selection evidence but cannot prove
that an unselected shard is unaffected. Before PR readiness, run the complete
local equivalent:

```bash
./scripts/validate-repo.sh --skip-unit-tests
./scripts/project-python scripts/test-shards.py run-all
```

Hosted Repository Validation always executes all manifest shards with
`fail-fast: false` plus the repository-wide checks. Exactly one platform-facing
aggregate job is named `Validate repository`; it succeeds only when manifest
planning, repository checks, and the complete shard matrix all succeed. A
failed, cancelled, skipped, timed-out, or missing component cannot produce
aggregate success. Individual shard job names are diagnostic only and must not
become required-check or ruleset contracts. `--skip-unit-tests` remains only a
CI/local orchestration option; unknown, duplicate, extra, and positional
arguments fail before validation begins.

For docs-only release readiness work, also run:

```bash
git diff --check
```

When the changed scope includes Python helpers or tests, record the active Python runtime before running Python checks:

```bash
./scripts/project-python --version
./scripts/project-python -c 'import sys, yaml; print(sys.executable); print(yaml.__version__)'
```

This repository pins Python 3.12.9 with `.python-version`.

For the GitNexus adapter scope, run at least:

```bash
PYTHONDONTWRITEBYTECODE=1 ./scripts/project-python -m unittest tests.test_gitnexus_adapter
PYTHONDONTWRITEBYTECODE=1 ./scripts/project-python -m unittest \
  tests.test_memory_contract tests.test_memoryctl tests.test_eval_memory_contract
./scripts/project-python scripts/eval-memory-contract.py
./scripts/project-python scripts/eval-operational-evidence.py
./scripts/project-python scripts/eval-improvement-lineage.py
./scripts/project-python scripts/eval-improvement-proposal.py
./scripts/project-python scripts/eval-candidate-evaluation.py
./scripts/project-python scripts/eval-memory-operation.py
./scripts/project-python scripts/eval-memory-qualification.py
./scripts/validate-repo.sh
git diff --check
```

Exercise executable-origin regressions as part of the adapter/loop suites:
ambient `PATH` must not select Git, GitNexus qualification must reject an
omitted executable, and an env-node GitNexus entry must reject an omitted Node
runtime. Live qualification must supply absolute machine-local CLI and, when
applicable, Node paths; record their fingerprints but never the paths.

Record any live qualification separately from fixture tests. Running the test
suite does not prove that a local GitNexus executable, Linux runtime, or existing
index was qualified.

For release-sensitive branch readiness, use the review primitive that matches risk:

```text
Use merge-review for main..HEAD.
Use merge-review-deep for release-sensitive main..HEAD.
Use merge-readiness-gate only when a formal readiness decision is required before PR handoff, merge readiness, or final human approval.
```

## Release Notes Review

When updating release notes, verify each claim against repository files:

- skill group names match `catalog.yaml` and installer behavior;
- highlighted workflows exist under `skills/`, `workflows/`, `templates/`, or `policies/`;
- safety claims match `AGENTS.md`, `docs/usage-model.md`, and `policies/human-gate-policy.md`;
- verification commands are current and runnable from the repository root;
- no private paths, credentials, local runtime state, logs, caches, or machine-specific config are included.

Do not backfill post-release maintenance changes into historical release notes such as `docs/release-notes-v0.1.0.md` unless the file is explicitly converted to cumulative or current release notes.

## Tag And Publish Gate

Codex may prepare tag or release readiness evidence, but it should stop before creating tags or publishing releases unless the maintainer explicitly authorizes the exact action.

Before tag or release publication, report:

- target branch and HEAD SHA;
- proposed tag or release name;
- release notes path and summary;
- verification commands run and results;
- review or gate evidence used;
- skipped checks and residual risk;
- whether the action is reversible or requires manual recovery.

Also verify before either mutation:

- exact repository identity, target branch, and HEAD;
- exact proposed annotated-tag and Release payloads;
- absence of conflicting tag or Release state;
- transition safety: active tracked guidance remains true after a successful
  publication.

Tag creation and GitHub Release publication are separate mutations and retain
separate human gates. After each authorized mutation, use the connector-first
GitHub control plane to read back the resulting state. Confirm the annotated
tag object and dereferenced commit, then the Release target, draft state, and
prerelease state. If readback is absent or conflicts with the approved payload,
report publication as incomplete and stop; do not use a tracked coherence patch
as a substitute for repairing or completing platform state.

## PR Readiness Summary

For an existing PR, apply `policies/exact-head-merge-review-contract.md` before
reporting merge readiness. Pre-commit review evidence is input only. Require
successful exact-head hosted CI, current base/head/merge-base and range identity,
closed findings, zero unresolved threads, and an authorized platform-visible
receipt that was read back. The `exact-head-merge-review/v1` snapshot
records historical platform evidence only. Repeat the complete Merge Review whenever
the PR head changes.

Only the GitHub exact-head enforcement profile supports automated execution
verification with `scripts/review_execution.py adopt`. Other projects retain
their provider-neutral review evidence without this automated check.
For the GitHub profile, verify execution with `adopt` and require a
successful dedicated-App `Exact-Head Merge Readiness` check validated as
`exact-head-merge-readiness/v3`. Its trusted default-branch collector must
attach the check to the live PR head without executing PR-head code. The strict
JSON receipt, its digest, the upstream CI set, and check/App identity all bind
the readiness result. GitHub natively blocks stale heads and unresolved
conversations; relevant receipt/finding/range events reproject the check after
controller processing and do not claim an atomic edit/merge transaction. The readiness check cannot satisfy its own
upstream CI requirement. GitHub App setup, ruleset updates, and ruleset
activation are separate human gates; ordinary offline validation remains
network-independent.

A release or PR readiness handoff should include:

- changed files and why they are in scope;
- roadmap or release note updates;
- validation and review evidence;
- unresolved questions or skipped checks;
- human gate required for commit, push, PR creation, merge, tag, release publication, platform comments, or review submissions.

For v0.23.0, the thin local M1 pilot is a public installed capability and thus
uses the pre-1.0 minor candidate classification. Its synthetic qualification
must be reported as awaiting a human decision, never as activation, promotion,
or real-world efficacy evidence.

Stop and ask before any external write if the target, permissions, release version, tag name, source of truth, or verification evidence is unclear.
