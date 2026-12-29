# 進階工作流 reference / Advanced workflow reference

先讀 [README 的用途、快速開始與安全界線](../../README.md)。本頁保留長篇操作細節、
原命令、prompts 與歷史來源，供按需查閱；不是第二份規範，也不會隨技能安裝。
使用既有 [usage model](../usage-model.md)、[技能選擇](../skill-selection-guide.md)、
[主／子代理設定](../main-agent-and-subagent-settings.md)、[Hermes](hermes-agent.md)
與 [local model mapping](local-model-mapping.md)，不在此複製專題指南。

Read the [README onboarding and safety boundaries](../../README.md) first. This
human-only reference preserves detailed operations, original commands/prompts
and historical provenance. It is not another normative contract or installed
resource. Follow the linked authoritative policies and selected operation's
reference; load advanced material only when its trigger applies.

命令與 identifiers 為兩語共用，從 source 執行的例子以 repository root 為 cwd。
`/path/to`、`/trusted/project`、digests 與 runtime facts 都是需核對並替換的 placeholders，
不是當次資格。安裝、uninstall、force、profile、Memory、GitNexus／hooks 例子不會
自行授權執行；刪除須確認，opt-in 須明確選擇，先讀各例旁的前置與失敗處理。
Installed-skill 的 Python 例子與 source 的 tracked resolver 是不同環境，不可互換。

Commands and identifiers are shared by both languages. Run source examples
from the repository root. Replace and verify placeholder paths, digests and
runtime facts. Examples grant no authority to install, delete, force, activate
profiles/Memory/GitNexus/hooks or write externally. Confirm destructive actions
and read adjacent prerequisites/recovery limits. Installed-skill Python commands
use a separate environment from source checks through the tracked resolver.

| 查閱目的 / Need | 位置 / Read |
| --- | --- |
| Profiles、runtime facts、collision preflight | [Quick Start](#quick-start) |
| 原 prompt 與技能入口 / Original prompts and entrypoints | [Prompt examples](#prompt-examples) |
| Memory、evidence、GitNexus／hooks 邊界 | [Advanced boundaries](#advanced-boundaries) |
| 安裝、更新、rollback / Install, update, rollback | [Installation reference](#installation-reference) |
| Source checks 與 shards | [Verification reference](#verification-reference) |
| Skills、workflows、examples | [Catalog navigation](#skills-and-workflows) |
| 原內容、錨點與命令對照 / Source migration map | [Content crosswalk](#content-crosswalk) |

## Historical introduction

以下導言保留原 README 的點時演進紀錄；其中 dated/published 敘述不定義現在的
publication、model mapping 或 runtime 資格。版本依 `catalog.yaml`；當次 named mappings
依 [model policy](../../policies/model-selection-policy.md) 與 [設定指南](../main-agent-and-subagent-settings.md)。
歷史文件維持原狀，沒有再發布或啟用其功能。

The introduction below preserves the original point-in-time history. Dated or
published statements do not define live publication, mappings or runtime
qualification. `catalog.yaml` owns source/package version; the model policy and
settings guide own active named mappings. Historical records remain unchanged.

Hermes Agent 基礎 adapter 使用獨立安裝入口；既有 `shared` 標籤不宣告
Hermes 相容性。支援範圍、依賴、原生驗收與尚未支援能力見
[Hermes Agent 指南](../../docs/guides/hermes-agent.md)。Codex installer／plugin
不會自動安裝 Hermes adapters。


`codex-dev-skills` is an OSS engineering workflow pack with Codex CLI/Desktop
and a separately verified Hermes CLI entry path. Common engineering stages and
evidence are defined in [Portable Engineering Workflow](../../policies/engineering-workflow-contract.md);
runtime tools, credentials, capability qualification and installation remain separate.

維護本 repository 時先讀 [CONTRIBUTING.md](../../CONTRIBUTING.md)：實作前建立並
讀回 GitHub Issue 與 Issue-ID 遠端分支；使用 GitNexus 前處理過期索引。
這是本 repository 專屬流程，不隨技能安裝，也不要求其他 GitLab／GitHub
專案採用相同流程。

In current product naming, the Desktop surface runs inside the ChatGPT desktop
app. This repository retains `Codex Desktop` and `desktop` as compatibility
labels for Codex task, thread, worktree, and scheduling controls; those labels
do not make shared reasoning or subagent delegation Desktop-only.

It helps maintainers move beyond one-off prompts. Teams can combine reusable
skills, an executable loop contract, native goals, shared subagents, formal
gates, and thin runtime adapters to run bounded implementation, review,
handoff, and release-readiness workflows consistently.

Repository source/package version is declared by `catalog.yaml`; `install.sh`
and the package-local plugin manifest must match it. A matching release-notes
file is a point-in-time candidate-preparation record, not publication proof.
For this GitHub-hosted repository, current publication state comes from GitHub Release metadata
and the corresponding annotated tag through the connector-first control plane.
The installed release-state contract is provider-neutral. Ordinary offline
validation checks source/package parity and candidate structure without network
access. Active guidance intentionally carries no mutable latest-release or
development-candidate pointer. See the
[release-state contract](../../policies/release-state-contract.md).

The v0.18.2 source snapshot refreshed the public Codex CLI/MCP compatibility
boundary for the 2026-08-24 `codex mcp-server` deprecation and added a
backward-compatible `--skip-unit-tests` validator mode so exact-head CI keeps
all checks and one full discovery pass without rerunning the validator's
44-module focused subset. It did not remove general MCP client support, weaken
repository validation, or change runtime, installer, security, data, or
completion authority contracts.
Issue #175 / PR #176 published the post-release state-coherence patch at merge
commit `b5cb03ae467222215f42c3081cad796ad3a2ecf3`; the annotated `v0.18.1`
tag and non-draft, non-prerelease GitHub Release bind that exact commit. The
repository has no deployment target or publish/deploy workflow, so deployment
is not applicable and GitHub Release publication is not deployment evidence.
This is historical traceability, not a current-publication pointer.
v0.18.0 published the Desktop Runtime
Wrapper V1 retirement through Issue #174 / PR #173 at merge commit
`3b789e2f9749f2643b6fe75397d22f6e21a71ce2`; the annotated `v0.18.0` tag and
non-draft, non-prerelease GitHub Release bind that exact commit. The repository
has no deployment target or publish/deploy workflow, so deployment is not
applicable and GitHub Release publication is not deployment evidence. v0.17.1
published the documentation-coherence patch through Issue #167 / PR #168.
Memory M1 was published in v0.14.0 through Issue
#147 / PR #148. v0.14.2 published the installer-backup isolation
hotfix through Issue #151 / PR #152. v0.15.0 published lower-overhead agent
coordination guidance and a Terra-high `senior` routing tier through Issue #153
/ PR #154. v0.15.1 published the CLI/Desktop/GitHub control-plane compatibility
patch through Issue #155. v0.16.0 published the exact GitNexus index lifecycle
and content-bound evidence identity through Issue #157. v0.16.1, published
through Issue #159, makes qualification and refresh share one configured,
bounded deadline without changing the M0/M1 feature or authority baseline.
v0.16.2, published through Issue #161 / PR #162, refreshes the independent CLI
and Desktop adapters for CLI 0.149 session dashboard/queue behavior and
immutable Desktop thread sharing without changing shared completion authority.
v0.16.3, published through Issue #163 / PR #164, established the historical
Desktop runtime wrapper V1 retirement preparation; Issue #171 subsequently
retired the obsolete helper family while preserving independent security
fixtures and native runtime contracts.
v0.17.0, published through Issue #165 / PR #166, adds a shared context-continuity
assessment, durable fresh-rollover checkpoint, single-writer transfer,
lineage/idempotency/anti-recursion, Desktop/CLI/IDE capability matrix, and a
clean non-interactive CLI fresh-continuation path. Two unfinished review/fix
rounds trigger assessment only; no task is created automatically.
V3-B remains the released evaluation baseline from v0.13.0.
The v0.12.1 compatibility patch through Issue #139 updated Desktop/CLI runtime
adapters and repository verification before V3-B without changing shared
completion authority.
V1 remains
the production workflow/authority core, V2a adds heterogeneous subagent
routing, V2b adds a backend-neutral external-memory safety contract, V2c-A
adds the qualified default-disabled GitNexus adapter/controller boundary, and
V2c-B adds optional trusted lifecycle freshness hooks. V2d-A adds the strict
offline `loop-operational-evidence/v0` envelope, run/iteration/failure/
environment/artifact document family, bounded taxonomy, redaction boundary,
typed relationships, synthetic fixtures, and deterministic evals. V2d-B adds
the separate `loop-improvement-lineage/v0` and
`loop-evidence-projection/v0` families, deterministic Markdown/typed-graph
views, and an optional non-mutating Obsidian reference profile without
changing V2d-A. V3-A adds the downstream
`loop-improvement-proposal/v0` family, deterministic integer scoring, stable
ties and duplicate suppression, complete evidence lineage, bounded structured
hypotheses/intents, and a stdout-only manual/CI CLI. All output remains
proposal-only behind an independent pending human/platform promotion gate.
V3-B adds the downstream `loop-candidate-evaluation/v0` family, bounded
same-policy synthetic baseline/candidate comparison, exact environment
equivalence, deterministic independent replay, a memory-off default with an
optional V2b-validated advisory-context seam, and a permanently
non-promotional packet.
v0.9.1 aligned the
public handoff, recorded one bounded notify-only adoption, and added repository
guardrails for index-only GitNexus analysis and ready-PR Issue linkage.
v0.9.2 refreshes the independent Codex CLI and Desktop runtime interfaces,
makes `~/.agents/skills` the safe default installer target while retaining an
explicit legacy mode, and adds an opt-in CLI-only bounded `start`/`resume`
session handoff adapter over the shared delivery layer. v0.9.3 adds one
repository-owned Code Mode tool-orchestration policy, deploys it with the
workflow groups that need substantial tool execution, and validates source,
installed-target, dependency, manifest, update, and runtime-reference
consistency. Runtime observations, handoff
receipts, external memory, GitNexus metadata, hook output, and linkage CI
remain advisory and never replace repository, Git, verification, review,
protected authorization, accepted platform state, or completion truth. No
activated production memory backend, scheduler, daemon, or automatic hook
activation is included.

V2d-A and V2d-B remain public, non-sensitive contract prerequisites. The
private manual/CI qualification and V3-A re-entry evidence remain outside this
repository; Issue #133 implements only the public evidence-to-proposal slice.
No slice moves private runtime state into public Git. See the
[Operational Evidence program](../../docs/programs/operational-evidence/README.md).

Issue #135 defines the staged re-entry roadmap. Issue #143 published V3-B in
v0.13.0, Issue #145 delivered Memory M0, and Issue #147 / PR #148 publish the
default-disabled local Memory M1 reference adapter in v0.14.0. V3-C resident
automation remains later and separately gated. V3-B exposes a provider-neutral
optional context seam, while M0 and M1 add separate operation, qualification,
and SQLite/FTS5 reference families without changing V2b or V3 authority. See the
[V3-B and Agent Memory roadmap spec](../../docs/loops/issue-135/roadmap-spec.md).

This is not a general prompt collection. It is a curated set of public, reusable workflow contracts for open source and team repositories.

## Who It Is For

- Open source maintainers who want Codex to help with routine repo maintenance.
- Teams using Codex CLI or Codex Desktop for implementation, review, and merge readiness.
- Contributors who need explicit human gates before destructive actions, pushes, releases, or merges.
- Early adopters who want reusable skills instead of one-off prompts.

## Quick Start

日常開發若選擇檔案安裝，建議先用 `--native` 安裝同一任務內的審查與交付流程。
已使用 Plugin 的同一個設定檔請略過此步驟。獨立工作階段與固定角色可視需要另選。

For everyday work in one CLI or Desktop task, we recommend the following
filesystem installation. Skip it if this profile already uses the plugin.

```bash
./install.sh list
./install.sh install --native
```

For long projects that need separate sessions, choose
`./install.sh install --orchestrated` instead. See
[task boundaries and handoff](../context-continuity.md).

The `--native` selection includes review, delivery and shared gates. Use the next two examples
as alternatives if you only need one workflow. Delivery alone omits the
review skills. See the [installation guide](../../README.md#installation)
for optional adapters and role profiles.

Install CLI-compatible review workflows to get the normal `code-review` and `docs-review` entry points:

```bash
./install.sh install codex-review-workflow
```

Install CLI-compatible loop, implementation, and delivery workflows when you want Codex to keep a bounded objective moving through planning, implementation, verification, review, documentation sync, continuation, and formal gates:

```bash
./install.sh install codex-delivery-workflow
```

Install the CLI-only live session handoff adapter separately. This group
depends on the shared delivery workflow but does not alter Desktop packaging:

```bash
./install.sh install codex-cli-session-handoff
```

Loop Engineering V2a custom-agent profiles are a separate opt-in because they
write local runtime configuration. Inspect the inventory and mapping metadata,
then install only when wanted:

```bash
./install.sh manifest | rg codex-agent-profiles
sed -n '1,240p' skills/loop-engineering/references/agent-profile-registry.json
./scripts/project-python scripts/validate-agent-profiles.py
```

The profile group is excluded from `--all`. Set
`CODEX_CUSTOM_AGENTS_DIR=/trusted/project/.codex/agents` together with
`CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS=YES` for explicit trusted-project
adoption. Shared skills do not choose a permanently current model; runtime
profiles are replaceable and must be preflighted.

Create a runtime-facts JSON file from the active public runtime/model surface;
do not inspect Desktop databases, sessions, logs, auth, caches, or private state.
Omit unknown model fields instead of guessing:

```json
{
  "custom_agent_surface": "available",
  "parent_sandbox_mode": "workspace-write",
  "available_models": ["replace-with-a-model-reported-by-this-runtime"],
  "reasoning_efforts": {
    "replace-with-a-model-reported-by-this-runtime": ["medium"]
  },
  "compatible_profiles": {},
  "parent_default": {
    "available": true,
    "capability_classes": ["balanced-worker"],
    "capability_tiers": {"balanced-worker": ["everyday"]}
  },
  "sequential": {
    "available": true,
    "capability_classes": ["balanced-worker"],
    "capability_tiers": {"balanced-worker": ["everyday"]}
  }
}
```

`parent_sandbox_mode` is current-session evidence from the active public
runtime/configuration and is required for every fresh custom-profile route.
A `workspace-write` workflow expectation requires a parent sandbox at least
`workspace-write`; unknown parent permissions fall back without declaring that
profile ready. Custom agents inherit the parent sandbox and approvals; retained
profile `sandbox_mode` is a workflow expectation, not a separate technical
sandbox. Read-only reviewers under a writable parent must still follow their
read-only instructions. If acceptance requires technical read-only isolation,
verify a read-only parent/control surface or stop the dependent operation.
Version 2 parent/default and sequential fallbacks require both
`capability_classes` and `capability_tiers`; version 1 route inputs retain their
legacy fallback interpretation.

Preflight each role before installation. Scan both the destination root and the
other applicable configuration layer so an alias filename with the same agent
`name` is still detected. For user-level adoption from a trusted project:

```bash
./scripts/project-python scripts/validate-agent-profiles.py preflight \
  --role loop_v2a_balanced_worker \
  --runtime-facts /path/to/runtime-facts.json \
  --destination-root ~/.codex/agents \
  --agent-root .codex/agents
./install.sh install codex-agent-profiles
```

For project-scoped adoption, scan the project destination and the user layer,
then install with the same explicit target:

```bash
./scripts/project-python scripts/validate-agent-profiles.py preflight \
  --role loop_v2a_balanced_worker \
  --runtime-facts /path/to/runtime-facts.json \
  --destination-root /trusted/project/.codex/agents \
  --agent-root ~/.codex/agents
CODEX_CUSTOM_AGENTS_DIR=/trusted/project/.codex/agents \
CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS=YES \
./install.sh install codex-agent-profiles
```

The collision preflight checks TOML `name` identities across those roots. For
install and update, the installer first validates the repository profile
sources against the canonical installed-skill registry, then preflights all
declared profile destinations before changing any dependency skill, template, or
profile. Dependency installation retains the existing installer sync behavior;
the all-profile preflight prevents a profile collision from causing a partial
expanded-group update. It also protects profile paths from overwrite, symlink
traversal, and partial group mutation. After install, validate the
deployed directory and identify it explicitly
so byte-identical expected instances are distinguished from modified or
cross-root collisions:

```bash
python3 ~/.agents/skills/loop-engineering/scripts/profile_preflight.py \
  --profile-dir ~/.codex/agents \
  --destination-root ~/.codex/agents \
  --agent-root .codex/agents
python3 ~/.agents/skills/loop-engineering/scripts/profile_preflight.py preflight \
  --profile-dir ~/.codex/agents \
  --destination-root ~/.codex/agents \
  --agent-root .codex/agents \
  --role loop_v2a_balanced_worker \
  --runtime-facts /path/to/runtime-facts.json
```

When `CODEX_DEV_SKILLS_TARGET=legacy` selects the compatibility skill root,
replace `~/.agents/skills` above with `~/.codex/skills`. A non-empty
`compatible_profiles` runtime fact must contain structured validated evidence
(`name`, absolute regular TOML path, capability class and tier,
config/model/reasoning booleans, expected sandbox,
allowed workflow scope, and profile digest),
not a bare profile name. Preflight exits `0` for `ready` or `fallback-safe`, `2` for a required
`human-gate`, and `1` for invalid input. Its JSON distinguishes `ready`,
`unknown`, `unavailable`, `sandbox-constraint-unknown-or-widening`, and
`custom-surface-unavailable`; a safe fallback is
not a claim that the requested model/profile is available.

The production `loopctl.py agent-route` command reruns this preflight and only
selects a custom-agent profile when the matching TOML is actually present in
the declared destination with the expected digest. Pre-install `ready` means
the source is adoptable; it does not claim the role is already installed. The
route document must point to the canonical registry shipped with the installed
skill. Runtime/model facts are separate current-session evidence and are
required on the command line:

```bash
python3 <skill-dir>/scripts/loopctl.py agent-route <decision-input.yaml> \
  --runtime-facts /path/to/current-runtime-facts.json
```

Integrate a worker receipt only after reading the current Git checkout, worker
artifacts, main-agent verification artifacts, and selected profile from their
trusted roots. The assignment freshness flag is a current-session assertion,
not repository data:

```bash
python3 <skill-dir>/scripts/loopctl.py agent-integrate <receipt.yaml> \
  --repo-root /path/to/current/repository \
  --artifact-root /path/to/worker-output \
  --verification-root /path/to/main-agent-verification \
  --assignment-fresh \
  --profile-path /path/to/selected-custom-profile.toml
```

Omit `--profile-path` only when the route receipt records a parent/default or
sequential fallback rather than a selected custom profile. Integration rejects
same-commit branch switches, stale Git revisions, missing or symlinked files,
worker and verification digest mismatches, alternate profiles, and
self-attested current-state fields in the receipt document.

Route contract version 2 preserves the four workflow capability classes and
adds ordered capability tiers. Current daily profiles use GPT-6 Luna-low for
mechanical reads, Luna-high for exploration, GPT-6.1 Sol medium for balanced work,
GPT-6.1 Sol high for senior work and GPT-6.2 Sol high for routine review.
The advanced worker uses GPT-6.3 Astra high. Deep review and exceptional
research use GPT-6.3 Astra xhigh. Both security reviewer profiles recommend
GPT-6.1 Sol high. See the [model selection policy](../../policies/model-selection-policy.md)
for escalation and evidence requirements. Tier labels
are policy minima, not measured model rankings or token-price estimates.
Exact model and reasoning availability remains current-session runtime evidence.
Selection uses the lowest sufficient same-class tier and never silently lowers
high-risk review requirements. The routine reviewer is V2-only; V1 retains its
existing high-risk routing semantics.

The three `loop_v2a_astra_*` profiles require separate opt-in and qualification.
Their names do not establish the model or effort used. The
[dated Astra decision](../../docs/astra-xhigh-profile-decision.md) remains historical;
[Shared role defaults](../plans/issue-444-role-defaults.md) records the role matrix and comparison limits. No task-quality or billing superiority
is inferred from a role name or rate table.
Installation alone does not enable candidate routing. The explicit version 2
interface accepts `enabled_candidates` in current-session runtime facts, keyed by candidate name,
with its exact `profile_sha256` and a non-empty `quality_evidence` reference to
operator-verified real-model results for that class/tier. Include `model_surface`
with `runtime` (`cli`, `desktop`, or `api`), `source`, and `observed_on` (ISO date).
These are trusted caller assertions, not an automatic quality grader. Do not
populate them from synthetic fixtures or merely from a model availability list.
Omit a candidate after failed or unverified qualification. See
[the Astra adoption and measurement record](../../docs/astra-routing.md) for the exact
facts shape, evidence boundaries, and outstanding real-model qualification.

For the optional GPT-6.1 Sol-medium everyday main-agent preset, user versus project settings,
installed child-profile locations and effort escalation guidance, see
[main-agent and subagent settings](../../docs/main-agent-and-subagent-settings.md).
The preset is an example only; installation does not change personal defaults.

For normal workflow delegation, the parent prepares current CLI or Desktop
facts and the router automatically discovers an explicitly approved user
qualification store. Users do not supply candidate JSON or a qualification
path on every task. The store binds reviewed task scope, runtime, optional expiry and
evidence/profile digests; it never supplies cached availability. An explicit
empty `enabled_candidates` object opts out for the current invocation. See
[automatic qualification loading](../../docs/agent-qualification-autoload.md).

The deterministic task role remains the baseline role. An enabled, qualified,
available, installed candidate for that exact role may be selected; otherwise
routing retains the baseline and existing sufficient-tier fallback. Candidates
never enter implicit alternative-profile searches, including legacy v1 routes.
`profile_selection` in the digest-bound receipt records the attempt, qualification
reference, runtime source, and candidate state. `runtime_mapping` records the
actual execution choice. Native direct role invocation is outside this router's
qualification enforcement; these files do not change personal runtime settings.

The `loop_v2a_` filename and role namespace identifies the V2a heterogeneous
agent-routing contract; it is not the current repository release or V3 program
version. Renaming installed profiles requires a separately reviewed migration
with aliases, collision handling, installer state migration, and a documented
compatibility window.

Rollback user-level adoption only after reviewing local differences:

```bash
./install.sh diff codex-agent-profiles
./install.sh uninstall codex-agent-profiles --yes
```

For project-scoped rollback, use the same target variables used for install:

```bash
CODEX_CUSTOM_AGENTS_DIR=/trusted/project/.codex/agents \
CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS=YES \
./install.sh diff codex-agent-profiles
CODEX_CUSTOM_AGENTS_DIR=/trusted/project/.codex/agents \
CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS=YES \
./install.sh uninstall codex-agent-profiles --yes
```

Uninstall requires target-bound inventory ownership and refuses modified/unknown
content before deleting anything. Updates use the current installer with a supported
fixed local `--source`. Cross-version changes must explicitly select all managed groups.
Metadata-only legacy receipts cannot prove target-root ownership; automatic migration
is unsupported. Identical imported files are not adopted. `--force` does not waive
content, ownership, path, profile-reservation or receipt checks.

Install, update, downgrade and uninstall share the existing transaction engine.
It handles new and retired files, stages outside known discovery roots/selected
targets, retains originals through full payload/Core and receipt readback, and rolls
back failures. Verified reconstructible originals need no permanent whole-package
backup after success. Historical backups and unknown data remain untouched. Failed
recovery or cleanup returns nonzero with exact retained locations.

The lock coordinates cooperating installers with the same canonical state namespace.
It does not provide hostile same-UID isolation, crash atomicity across roots, or
coordination across distinct state roots targeting one destination. Use OS/account
isolation for that threat. Unsafe owner/mode, links, receipts, flags and cross-filesystem
renames stop; the installer does not repair them.

See [固定來源安裝與回復 / Fixed-source installation and recovery](../installer-source-integrity.md)
for both language versions, supported source identities, opt-in profile behavior,
legacy migration limits and recovery steps. Removing profiles leaves V1
shared/sequential semantics available.

`codex-review-workflow`, `codex-delivery-workflow`, and
`codex-cli-session-handoff` install their shared dependencies automatically.
Install `shared-review-gates` directly only when you want the formal gate
adapters and orchestration templates without the review primitives.

Use the installed skills in Codex by name, for example:

```text
Use loop-engineering for issue #123 and keep the bounded objective moving until PR readiness or the next human gate.
Use implementation-slice to make this focused parser fix and run the targeted tests.
Use code-review on the current working tree.
Use docs-review for the docs-only changes in this branch.
Use milestone-continuation for MVP1.
Use merge-review for main..HEAD.
Use merge-review-deep for the release-sensitive main..HEAD diff.
Use merge-readiness-gate before PR handoff for main..HEAD. Treat the result as gate evidence only; do not commit, push, merge, deploy, post platform comments, submit reviews, or perform other external writes unless explicitly authorized.
```

For Codex Desktop delegated delivery, install the Desktop group only when that workflow is intentional:

```bash
./install.sh install desktop-delivery-workflow
```

That group includes separate adapters for project delivery, task/thread
handoff, and explicitly requested sidebar organization. Installing it does not
authorize any live Desktop mutation.

## How Projects Use These Skills

These skills work best when the target repository keeps durable project context in files that Codex can read before editing: repo-level `AGENTS.md`, project specs, implementation plans, review templates, and policy files.

The workflows are not limited to single task-id execution. When scope is clear, they can advance a bounded milestone slice, such as one MVP capability area, through discovery, planning, implementation, verification, review, documentation sync, and PR readiness.

Global Codex guidance adds useful baseline safety, while repo-level files define the project-specific source of truth. See `docs/usage-model.md` for the recommended project artifacts, delivery scope, and instruction layering model.

For adoption examples that pair well with this repository:

- [examples/global-codex-profile.md](../../examples/global-codex-profile.md) shows a reusable user-level baseline for `~/.codex/AGENTS.md`.
- [examples/project-agents-overlay.md](../../examples/project-agents-overlay.md) shows how a repository can layer project-specific rules without weakening global safeguards.
- [examples/project-workflow-overlay.md](../../examples/project-workflow-overlay.md) shows a compact project workflow overlay for delegated delivery, review closure, PR readiness, and release/tag gates.

<a id="prompt-examples"></a>
## Usage Examples

These examples are written as prompts you can give to Codex after installing the relevant skill group.

### Focused Implementation

Use `implementation-slice` when the desired change is clear and should stay small:

```text
Use implementation-slice to add validation for empty config values.
Read the existing parser tests first, keep the change scoped, run the smallest relevant test command, and do not commit.
```

Codex should inspect repo instructions and current git state, edit only the needed files, run focused verification, inspect the diff, and report residual risk.

### Choosing An Entry Point

For a compact first-time decision guide, see [docs/skill-selection-guide.md](../../docs/skill-selection-guide.md).
It also explains when to choose routine review versus deep review for code, docs, and merge readiness work.

Use the smallest entry point that matches the request:

- `implementation-slice` for one clear coding task.
- `planning` when the next action or DoD needs to be defined before editing.
- `code-review` for ordinary read-only review of code or mixed diffs.
- `loop-engineering` when the user explicitly selects durable loop execution or
  the repository requires its loop spec, ledger and production decision contract.
- `project-orchestrator` when Codex should classify the task, choose the next safe action, or decide whether to continue, hand off, review, or stop.
- `project-delivery` when the objective is larger than one task but still bounded.
- `milestone-continuation` when a bounded milestone should be checked and advanced across repeated invocations until complete or blocked by a human gate.
- `cli-session-handoff` only after shared orchestration has selected a bounded
  handoff and the user explicitly authorizes one new, resumed, forked,
  dashboard, or queued-message CLI session action.

Ordinary bounded delivery and baseline subagent work do not require a loop
ledger. The `loop-engineering`, CLI handoff and Desktop delegation entry points
link operation-specific references; read the selected operation's contract and
keep optional memory, qualification, GitNexus and recovery details unloaded
unless their triggers apply. Full contracts remain available in both filesystem
and plugin installations.

If `project-orchestrator` receives a single clear implementation task, it should route to `implementation-slice` semantics and avoid unnecessary project-level planning.

For automated review closure, let `project-orchestrator` or `project-delivery`
compose the primitive shared workflows. Two unfinished review/fix rounds are
the default reassessment point, not an automatic stop. An explicit user or repo
maximum is a hard limit. Reuse review evidence while its diff, scope and source
assumptions remain valid; a formal gate alone does not require a second review.
A changed change-request head still requires complete exact-head Merge Review.
At the reassessment point, assess context health without automatically replacing
the task. See
[Context Continuity And Fresh-Context Rollover](../../docs/context-continuity.md).

### CLI And Desktop Entry Paths

原生優先：目前工作內有界 subagent 與真正獨立的 task/thread/session 分開選擇。
若當次公開原生工具與契約相符，直接沿用其 create／dispatch／wait／result 生命週期，
不另加控制器；主代理仍核對 scope、ownership、來源與產物。以下既有 CLI handoff
是有條件的獨立 session adapter，沒有變成每次委派的必經路徑，也沒有被刪除。
Private clone／expected HEAD／replay 等保障未證明與另一原生路徑等價。

Prefer native operations when their contract fits. A bounded subagent within
current work differs from a truly separate task/thread/session. Reuse native
create/dispatch/wait/result directly, while the parent verifies scope,
ownership, source and artifacts. The existing CLI handoff below remains a
conditional separate-session adapter. It is neither mandatory for ordinary
delegation nor removed. Equivalence of its private-clone/expected-HEAD/replay
safeguards with another native route remains unverified.

Codex CLI enters the shared layer directly through skills such as
`loop-engineering`, `project-delivery`, `project-orchestrator`, and the review
primitives. CLI `/agent` exposes shared subagent threads.
User-facing CLI session controls such as `/new`, `/fork`, `/resume`, and
`/archive` manage saved CLI sessions; they are not aliases for Desktop
`create_thread` callables.

CLI `/plugins` opens the universal plugin browser, `/import` imports supported
setup from another agent, and `/memories` controls local memory use for the
current chat. These are runtime configuration or personalization controls, not
`cli-session-handoff` operations. Imports leave existing setup in place, so
review imported skills/plugins for duplicate names before adding this pack
through another distribution path.

After shared orchestration selects a bounded handoff,
`cli-session-handoff` may use the documented stable `codex exec --json` and
`codex exec resume <SESSION_ID> --json` surfaces. It may also use the observed
and locally qualified public-help `codex exec fork <SESSION_ID> --json`
surface. The
adapter requires one exact authorization, a clean canonical Git worktree,
matching expected HEAD, an explicit read-only or workspace-write sandbox, and
a fixed no-publication/no-recursion prompt boundary. The child runs in a
disposable private clone; an authorized write result is transferred as a
bounded patch only after the original clean worktree is rechecked. It captures
only a bounded receipt and replaces child-summary text with a fixed omission
marker. It does not use Desktop identifiers, app-server,
private session files, or child output as repository completion evidence.
For a long-running interactive task that needs a new chat while preserving
saved history and an existing checkout/worktree, the adapter may instead
prepare the public `codex fork <SESSION_ID>` command with an exact UUID and an
explicit `tui.resume_cwd` current/session choice. That is a manual interactive
handoff; the private-clone executor does not automate it.

CLI 0.149 also exposes `codex agents` and `codex queue`. Treat `codex agents`
as an interactive CLI control plane: observation is coordination evidence, and
start/open/rename/stop actions each require exact mutation authority. Prepare
`codex queue` manually only with a canonical session UUID and one bounded,
nonsensitive message represented as one argv token without shell interpolation;
queue acceptance proves dispatch/wakeup only. Neither
command enters the private-clone executor or becomes shared completion
authority. `codex doctor --json` is redacted diagnostic evidence only.

Use `/app` in an interactive CLI session, or `codex app <path>` from the shell,
when the user intentionally wants to continue in the ChatGPT desktop app. Once
there, `desktop-project-delivery` may add Desktop task, thread, worktree,
handoff, or scheduling controls while still routing execution, verification,
review, and completion through the shared layer. A surface transition changes
the runtime adapter, not the objective, authority, or completion contract.

### Routine Code Review

Use `code-review` when you want read-only feedback on a working tree, branch, or patch. This is the normal user-facing entry point for code review:

```text
Use code-review on the current working tree.
Prioritize correctness bugs, regressions, missing tests, and contract risks. Stay read-only.
```

Expected output starts with findings, then questions and re-runnable verification commands.

Use `code-review-gate` only when a workflow needs a formal gate before commit readiness, PR readiness, or merge readiness.
The gate is a thin adapter: it routes routine diffs to `code-review`, escalates high-risk diffs to `code-review-deep`, records evidence, and blocks on unresolved MUST-FIX findings.

### Routine Documentation Review

一般文件審查與局部實作先讀共用核心，再依 gate、返工、委派及工具編排情境載入細則；
來源對照、安裝相容與量測限制見 [政策載入說明](../../docs/policy-loading.md)。

Use `docs-review` when you want read-only feedback on docs-only or docs-dominant changes. This is the normal user-facing entry point for documentation review:

```text
Use docs-review on the current working tree.
Check accuracy, stale names or links, unsupported claims, and confusing structure. Stay read-only.
```

Use `docs-review-gate` only when a workflow needs a formal documentation gate before commit readiness, PR readiness, or merge readiness.
The gate is a thin adapter: it runs `docs-review`, records evidence, checks for private paths, local runtime state, unsupported claims, and stale instructions, then blocks on unresolved MUST-FIX findings.

### Orchestrated Review Closure

Use `project-orchestrator` when Codex should implement, review, fix blockers, and re-review until it reaches a human gate:

```text
Use project-orchestrator to implement the requested docs validation improvement.
Run at most two review/fix rounds. Stop before commit, push, PR creation, release, platform comments, review submissions, or any external write.
```

The orchestrator uses the smallest shared primitives that fit the current state: `implementation-slice`, `docs-update`, `code-review`, `code-review-deep`, `docs-review`, and merge-readiness workflows when applicable. It uses `code-review-gate` or `docs-review-gate` only for formal commit readiness, PR readiness, merge readiness, or repo-policy blocking decisions. This keeps the same closure model usable in Codex CLI and Codex Desktop.

### GPT-6 Daily Routing

一般實作使用 GPT-6.1 Sol，查讀使用 GPT-6 Luna。GPT-6.2 Sol high 承接 everyday
審查，advanced 使用 GPT-6.3 Astra high，deep 與 exceptional 使用 GPT-6.3 Astra xhigh。
兩個安全審查角色推薦 GPT-6.1 Sol high，選用條件見[角色設定](../main-agent-and-subagent-settings.md)。新路由保留獨立 class/tier、sandbox、
installed bytes 與 authority 檢查；既有 Astra candidates 仍需 qualification。
詳見 [共享角色預設](../plans/issue-444-role-defaults.md)。官方費率與歷史有界 CLI 驗收不等於
實測成本優勢或所有 runtime 的模型資格；歷史 receipts 按各自政策版本驗證。
技能入口按階段載入必要引用，返工先分類與重評。

<a id="advanced-boundaries"></a>
### Loop Engineering

Use `loop-engineering` for an explicitly selected durable loop or an existing
repo-owned loop contract. Ordinary bounded delivery uses `project-delivery`;
autonomous progress alone does not require a ledger:

```text
Use loop-engineering for issue #123.
Read the issue, repo instructions, implementation plan, task manifest, review evidence, and current git state before editing.
Continue through planning, implementation, verification, review, docs sync, continuation, and PR readiness while the objective and DoD remain clear.
Stop before destructive actions, external writes, commit, push, PR creation, merge, release, deploy, platform comments, review submissions, material risk, or unclear source of truth unless I explicitly authorize the exact action.
```

The loop entrypoint repeatedly bootstraps from durable repository files,
executes the production route and transition contract, verifies evidence, and
decides whether to continue, prepare a handoff, stop, or complete. When the user
explicitly requests a native goal, Goal mode controls progress without widening
permissions or replacing repository completion evidence. Independent bounded
packets may use shared subagents in current Desktop, CLI, and IDE runtimes. See
[docs/loop-engineering.md](../../docs/loop-engineering.md),
[workflows/loop-engineering-workflow.md](../../workflows/loop-engineering-workflow.md),
and [native runtime capabilities](../../docs/native-runtime-capabilities.md).

The active skill invokes `loopctl.py decide` with a structured decision input
and an explicit trusted `--protected-history-sha256 <verified-digest-or-none>`;
the prose route table explains the result but does not replace the executable
routing function.

For long review/fix loops, use the separate read-only continuity assessment:

```bash
./scripts/project-python skills/loop-engineering/scripts/loopctl.py \
  context-health /path/to/context-health.yaml
./scripts/project-python scripts/eval-context-continuity.py
```

The five outcomes are continue, reground, parallel bounded subagent delegation,
fresh rollover preparation, and a human gate. Fork keeps completed conversation
history; fresh rollover starts only from the durable checkpoint. The source
stops writing before the destination becomes the sole delivery owner. Stable
lineage makes exact replay a no-op and rejects recursive rollover without
material progress. Graph lineage remains advisory and cannot create a task,
choose a writer, or prove completion.

The bundled comparison suite is provenance-labelled synthetic contract data:
it verifies fail-closed routing and bootstrap-inclusive accounting, not an
empirical A/B claim. The bounded v0.17.0 same-objective empirical pair is
recorded in
[`docs/loops/issue-165/paired-run-evidence.md`](../../docs/loops/issue-165/paired-run-evidence.md)
with raw-result fields, artifact digests, a predeclared rubric, and explicit
order/cache/generalization limits. It supported the v0.17.0 release candidate
without turning one pair into a universal performance claim.

When a loop needs durable memory across repeated invocations, workers, worktrees,
or handoffs, add a repo-owned loop ledger:

```text
Use loop-engineering for issue #123.
If the repo does not already have loop state, create docs/loops/issue-123/ from the loop spec, loop-state-ledger, task manifest, current-task-summary, iteration-report, and task-claim/lease templates.
Treat stable task definitions, validated events, the materialized ledger,
fenced claims, and verification/review evidence according to their documented
authority boundaries.
External memory may be used only as cache or coordination unless this repo explicitly defines a stronger reviewed authority model.
```

V2b makes that boundary executable without requiring a backend:

```bash
./scripts/project-python skills/loop-engineering/scripts/memoryctl.py --help
./scripts/project-python skills/loop-engineering/scripts/memoryctl.py validate <document.json>
./scripts/project-python skills/loop-engineering/scripts/memoryctl.py decide-retrieval <decision.json> \
  --trusted-conformance-receipts <current-session-trusted-receipts.json> \
  --trusted-source-digests <current-repository-source-digests.json>
./scripts/project-python skills/loop-engineering/scripts/memoryctl.py decide-write <candidate.json> \
  --trusted-acceptance-receipt-digests <current-session-accepted-receipts.json>
./scripts/project-python skills/loop-engineering/scripts/memoryctl.py conformance <transcript.json> \
  --trusted-source-digests <current-repository-source-digests.json> \
  --trusted-acceptance-receipt-digests <current-session-accepted-receipts.json>
./scripts/project-python scripts/eval-memory-contract.py
```

The caller-owned JSON inputs use exact shapes: trusted conformance receipts are
`{"<adapter-id>":{"receipt_digest":"<sha256>","adapter_fingerprint":"<sha256>"}}`;
trusted sources are `{"<repository-relative-path>":"<sha256>"}`; trusted
acceptance evidence is `{"receipt_digests":["<sha256>"]}`. These files are
control-plane evidence and must not be copied from the adapter transcript.

With no adapter, or with an unavailable, partial, unsupported, incompatible, or
untrusted adapter, the loop safely continues with V1/V2a and no memory. See the
[external memory contract](../../docs/external-memory-contract.md).

The Agent Memory M0 readiness contract and the thin, default-disabled,
local/manual/CI-only SQLite/FTS5 M1 safety/conformance baseline were published
in v0.14.0 through Issues #145 and #147. M1 remains optional and inactive: its
publication is not activation, promotion, or efficacy evidence, and missing or
drifted FTS5 support fails closed to no memory. M2 and V3-C remain behind new
evidence and explicit human decisions; PlugMem and Mem0 remain excluded.

V2d-A adds independently usable operational evidence without a backend:

```bash
./scripts/project-python skills/loop-engineering/scripts/evidencectl.py --help
./scripts/project-python skills/loop-engineering/scripts/evidencectl.py validate <document.json>
./scripts/project-python skills/loop-engineering/scripts/evidencectl.py validate-set <document.json>...
./scripts/project-python scripts/eval-operational-evidence.py
```

The validator accepts only strict `loop-operational-evidence/v0` JSON, checks
canonical digests, bounded failure taxonomy, redacted environment fields,
typed artifact references, and cross-document relationships, and always
preserves false authorization/completion/promotion invariants. It is offline,
does not dereference artifacts, and does not mutate a ledger or external
system. See the
[operational evidence contract](../../docs/operational-evidence-contract.md).

V2d-B adds independently usable improvement lineage and deterministic
projections without changing V2d-A:

```bash
./scripts/project-python skills/loop-engineering/scripts/improvementctl.py --help
./scripts/project-python skills/loop-engineering/scripts/improvementctl.py validate-set \
  <record.json>... --evidence <v2d-a-document.json>...
./scripts/project-python skills/loop-engineering/scripts/improvementctl.py project-human \
  <record.json>... --evidence <v2d-a-document.json>...
./scripts/project-python skills/loop-engineering/scripts/improvementctl.py project-graph \
  <record.json>... --evidence <v2d-a-document.json>...
./scripts/project-python scripts/eval-improvement-lineage.py
```

The human and typed graph outputs are source-derived, regenerable, and
non-authoritative. The optional Obsidian profile is declarative only; no vault
or graph runtime is installed or mutated. See the
[improvement lineage contract](../../docs/improvement-lineage-contract.md).

V3-A adds a proposal-only evidence-to-proposal layer downstream of unchanged
V2d-A/B:

```bash
./scripts/project-python skills/loop-engineering/scripts/proposalctl.py --help
./scripts/project-python skills/loop-engineering/scripts/proposalctl.py generate \
  --record <record.json> --evidence <v2d-a-document.json>
./scripts/project-python skills/loop-engineering/scripts/proposalctl.py validate \
  <proposal-set.json> \
  --record <record.json> --evidence <v2d-a-document.json>
./scripts/project-python scripts/eval-improvement-proposal.py
```

Generation reruns strict V2d validation, derives fixed integer scores,
suppresses exact structured duplicates, and preserves full lineage and role
separation. Output intents describe only patch, branch, artifact, or draft-PR
suggestions. The CLI cannot apply, commit, push, create a PR, approve, activate,
promote, merge, release, deploy, or write an external system. See the
[improvement proposal contract](../../docs/improvement-proposal-contract.md).

V3-B adds isolated candidate evaluation downstream of unchanged V2d-A/B and
V3-A and is released in **v0.13.0**:

```bash
./scripts/project-python skills/loop-engineering/scripts/evaluationctl.py --help
./scripts/project-python skills/loop-engineering/scripts/evaluationctl.py evaluate \
  <evaluation-input.json> --proposal-set <proposal-set.json> \
  --record <record.json> --evidence <v2d-a-document.json>
./scripts/project-python skills/loop-engineering/scripts/evaluationctl.py verify \
  <evaluation-result.json> <evaluation-input.json> \
  --proposal-set <proposal-set.json> --record <record.json> \
  --evidence <v2d-a-document.json>
./scripts/project-python scripts/eval-candidate-evaluation.py
```

The closed evaluator compares bounded synthetic observations under one fixed
policy and exact public environment equivalence; it never runs arbitrary
candidate code. Independent replay must match exactly. A promotion packet can
only report `qualified-awaiting-human-decision` or `not-qualified` and cannot
apply, approve, commit, push, create a PR, promote, merge, release, deploy,
activate, or write externally. `memory-off` is the default complete path.
Optional V2b-validated `synthetic-advisory` context is digest-bound data only
and cannot change policy, completion, authority, or promotion. No Memory M1/M2
backend, SQLite/FTS5, PlugMem, Mem0, provider/MCP integration, or V3-C is
included. See the
[candidate evaluation contract](../../docs/candidate-evaluation-contract.md).

Memory M0 is an additive offline readiness layer owned by Issue #145. It keeps
V2b and V3-B unchanged and adds no backend:

```bash
./scripts/project-python skills/loop-engineering/scripts/operationctl.py --help
./scripts/project-python skills/loop-engineering/scripts/qualificationctl.py --help
./scripts/project-python scripts/eval-memory-operation.py
./scripts/project-python scripts/eval-memory-qualification.py
```

`loop-memory-operation/v0` separates V2b eligibility, caller-owned exact
operation authority, authorized-request composition, future adapter execution,
atomic execution receipt, and independent acceptance. Requests require
caller-accepted trusted-time evidence and full-chain revalidation.
`loop-memory-qualification/v0` is a safety/conformance-only paired wrapper
around unchanged V3-B outputs because released V3-B cannot represent a
memory-off/on pair; its exact tuple includes the verifier and a scope-bound M1
receipt document. Memory-off remains complete, default, and zero backend/
filesystem touch. Physical purge, automatic migration, efficacy claims,
SQLite/FTS5 execution, schema/database creation, persistence, providers/MCP,
PlugMem/Mem0, automatic recall/write, and V3-C remain excluded. M0 is included
in **v0.14.0** and remains a non-backend authority and qualification layer. See the
[operation contract](../../docs/memory-operation-contract.md) and
[qualification contract](../../docs/memory-qualification-contract.md).

Memory M1 is an additive reference-adapter candidate owned by Issue #147. It
adds the explicit `loop-memory-sqlite/v0` local/manual/CI-only SQLite/FTS5
adapter without importing it from memory-off or any released V2/V3/M0 module:

```bash
./scripts/project-python skills/loop-engineering/scripts/sqlitectl.py probe
./scripts/project-python scripts/eval-memory-sqlite.py
```

The adapter requires an explicit approved machine-local state root, an exact
isolated FTS5 behavior probe and platform/build/tokenizer/schema fingerprint,
bounded structured query terms, parameterized SQL, complete M0 authority
reconstruction, and atomic logical state plus receipt. Extension loading, raw
SQL/FTS expressions, automatic migration/repair, physical purge, providers/
MCP, services, network, automatic recall/write, cross-host use, private data,
and efficacy claims remain excluded. The adapter is default-disabled and does
not install, activate, or promote itself. The reviewed reference baseline is
released in **v0.14.0**; publication does not establish efficacy or authorize
activation. See the
[M1 reference contract](../../docs/memory-sqlite-reference-contract.md).

V2c-A adds a default-disabled, version-gated GitNexus driver boundary. The live
macOS qualification covers GitNexus `1.6.9`, a runtime-produced qualification
fingerprint, and metadata schema `5`. Human-oriented `status` and `list` output is never parsed.
Although qualification observed a direct JSON query surface, this baseline
deliberately declares `read_query` and every write/upsert/invalidate/tombstone/
delete operation unsupported. It therefore cannot manufacture memory context
or report a successful backend mutation.

The runtime control-plane flow is:

1. **Qualify:** discover an explicitly configured executable, apply the regular
   file or explicit symlink policy, and bind its exact version, entry bytes,
   every script interpreter (when applicable), observed analyze flags, schema,
   and capability policy. Any drift requires qualification and V2b
   conformance again.
2. **Inspect status:** derive repository identity and freshness from the exact
   Git top-level with a real local `.git` marker (including reciprocal
   linked-worktree binding) and a verified commit-object HEAD;
   repository-local `core.worktree` cannot substitute an enclosing repository
   identity,
   a complete tracked snapshot, strict version-gated metadata, and the
   `gitnexus-index-identity/v1` sidecar. The sidecar binds the exact checkout,
   branch/detached state, HEAD, complete relevant content digest, dirty state,
   tool qualification, analyze configuration, indexed time, and observation
   time. Treat stale,
   dirty, missing, partial, unsupported, incompatible, corrupt, or unknown state
   as no memory.
3. **Enable:** opt in through machine-local runtime configuration. Executable
   paths, `GITNEXUS_HOME`, registries, indexes, and credentials never belong in
   repository files.
4. **Refresh when explicitly requested:** use only `analyze --index-only` with
   an expected HEAD, a unique isolated alias and `GITNEXUS_HOME`, offline
   extension policy, bounded environment, timeout, lock, replacement-object
   neutralization, and complete before/after worktree plus Git-administration
   checks. Automatic refresh remains disabled.
5. **Disable or roll back:** remove the runtime opt-in and ignore adapter
   receipts. Continue with repo-owned state; do not delete, reset, restore, or
   rewrite repository files or user indexes as part of rollback.

For maintainers running GitNexus directly in this repository, the tracked
`.gitnexusrc` sets `analyze.indexOnly` to `true`. This makes a bare
`gitnexus analyze` index-only by default and prevents GitNexus from generating
or rewriting repository instruction and provider-skill files. The repository
validator requires that exact minimal setting; `--skip-agents-md` is not an
equivalent substitute because it can still permit other generated files. CLI
and controller paths still pass `--index-only` explicitly so their invocation
evidence remains self-contained rather than depending only on repository
defaults.

The supported operator entrypoint is the repo-owned module. It persists no
configuration and redacts machine-local paths from JSON output:

PR base/head evidence is a separate library-only artifact:
`gitnexus-pr-review-identity/v1`, produced by
`build_pr_review_identity()` from two clean committed snapshots in the same
canonical repository. It is not an operator command and has no persistence or
adoption path. A consumer must recompute it from live qualified inputs and
compare `pr_review_identity_digest`; a supplied serialized document alone is
never trusted and its authority invariants never satisfy review, gates, or
completion.

```bash
ADAPTER=skills/loop-engineering/scripts/gitnexus_adapter.py
./scripts/project-python "$ADAPTER" qualify \
  --executable "$GITNEXUS_EXECUTABLE" --allow-symlink \
  --node-executable "$GITNEXUS_NODE_EXECUTABLE" --allow-node-symlink \
  --package-root "$GITNEXUS_PACKAGE_ROOT" \
  --accepted-executable-sha256 "$GITNEXUS_EXECUTABLE_SHA256" \
  --accepted-runtime-sha256 "$GITNEXUS_NODE_SHA256" \
  --accepted-package-sha256 "$GITNEXUS_PACKAGE_SHA256"

./scripts/project-python "$ADAPTER" status \
  --executable "$GITNEXUS_EXECUTABLE" --allow-symlink \
  --node-executable "$GITNEXUS_NODE_EXECUTABLE" --allow-node-symlink \
  --package-root "$GITNEXUS_PACKAGE_ROOT" \
  --accepted-executable-sha256 "$GITNEXUS_EXECUTABLE_SHA256" \
  --accepted-runtime-sha256 "$GITNEXUS_NODE_SHA256" \
  --accepted-package-sha256 "$GITNEXUS_PACKAGE_SHA256" \
  --git-executable "$GIT_EXECUTABLE" \
  --repo-root "$CANONICAL_REPO_ROOT" \
  --repository-id "$CANONICAL_REPOSITORY_ID" \
  --expected-remote "$EXPECTED_ORIGIN"
```

`status` is disabled by default. Add `--enabled` only to opt in for that one
status/handshake invocation; the current baseline still falls back to no memory
because `read_query` is unsupported. An explicit refresh additionally requires
a new, empty, pre-created machine-local home and two independent opt-in flags:

```bash
./scripts/project-python "$ADAPTER" refresh \
  --executable "$GITNEXUS_EXECUTABLE" --allow-symlink \
  --node-executable "$GITNEXUS_NODE_EXECUTABLE" --allow-node-symlink \
  --package-root "$GITNEXUS_PACKAGE_ROOT" \
  --accepted-executable-sha256 "$GITNEXUS_EXECUTABLE_SHA256" \
  --accepted-runtime-sha256 "$GITNEXUS_NODE_SHA256" \
  --accepted-package-sha256 "$GITNEXUS_PACKAGE_SHA256" \
  --git-executable "$GIT_EXECUTABLE" \
  --repo-root "$CANONICAL_REPO_ROOT" \
  --repository-id "$CANONICAL_REPOSITORY_ID" \
  --expected-remote "$EXPECTED_ORIGIN" \
  --expected-head "$EXPECTED_HEAD" \
  --gitnexus-home "$EMPTY_ISOLATED_GITNEXUS_HOME" \
  --lock-directory "$MACHINE_LOCAL_LOCK_DIRECTORY" \
  --enabled --confirm-explicit-refresh

./scripts/project-python "$ADAPTER" disable
```

Standalone `qualify` and `status` qualification retain the 10-second default
and `1..300` standalone limit. A `refresh` first validates its existing
`--timeout-seconds` value (`1..3600`, 120 by default), creates one monotonic
deadline, and charges executable qualification, repository preflight,
controller execution, and postconditions to that same budget. The deadline is
never reset between phases; detected absolute-budget expiry is
`probe-deadline-expired` and no index is adopted. The analyze runner receives a
bounded slice that reserves time for postconditions; exhausting that slice
before the absolute deadline remains `refresh-timeout` and is also fail closed.
Auto-on-demand hooks use the configured refresh deadline in
the same way, while notify-only hooks retain standalone qualification limits.

`--executable` and the caller-owned accepted entry/package digests are mandatory
and never fall back to ambient `PATH` or tool self-report. `--package-root`
must be a canonical machine-local directory containing the resolved entry; its
complete descriptor-bound regular-file tree and contained direct relative file
symlinks are compared before the CLI runs and at every later use. Derive the
accepted digests from a separately trusted package installation manifest or an
explicitly approved local measurement; adapter output cannot promote its own
measurement into caller-owned trust. Every
script entry is launched only through a bound native interpreter and that
interpreter identity is included in the qualification fingerprint. When the
resolved GitNexus entry begins with exact `#!/usr/bin/env node` or
`#!/usr/bin/env -S node`, `--node-executable` and
`--accepted-runtime-sha256` are mandatory; an allowed absolute
shebang interpreter is resolved and fingerprinted independently. Unsupported
launcher syntax and script-on-script interpreters fail closed. Omit the Node
arguments only for a directly executable or allowed non-env-node entry. Resolve
any permitted symlink target during local setup and keep machine-local paths
and accepted digests outside repository files. The caller must regenerate the
accepted evidence and rerun qualification/conformance after any entry,
interpreter, package, version, or capability drift.

Repository identity helpers likewise ignore ambient `PATH`, Apple developer
tool selectors, dynamic-loader variables, and executable-path environment
variables. Omitting `--git-executable` uses the operating system's default
executable search path (`os.defpath`); a trusted operator or library caller may
instead supply an explicit absolute path. The regular, canonical, non-symlink
Git executable is bound before every use, and no machine-local value is
committed.

Status and refresh fail closed before worktree-reading Git commands when local
or enabled worktree configuration defines content filters, external config
includes, or an external attributes file. The refresh lock directory must
resolve outside the repository to a current-user-owned directory that is not
group/world writable; parent symlinks and symlinked or hard-linked lock files
are rejected. Refresh takes its cross-process advisory lock on a verified
descriptor (not a pathname), uses `flock`, and rechecks the descriptor identity
after acquisition. It always takes a deterministic, fixed-OS-temp per-user lock
for the canonical repository root before any optional configured-directory
lock; different `TMPDIR` values or `--lock-directory` arguments cannot create
parallel refresh lanes. This protects cooperating same-UID local processes; it is
not a distributed lock or a defense against a same-UID process that can modify
the machine-local control plane. The same verified lock directory also holds a
device/inode-keyed lock for the isolated home. The controller keeps that home
open by descriptor for the full refresh, checks emptiness after locking and
again immediately before the runner, and therefore rejects cooperating
cross-repository reuse of one home.

`disable` is stateless: the caller stops supplying `--enabled` and ignores prior
receipts. It does not delete indexes or rewrite repository/user configuration.

V2c-B adds an optional hook runner on top of that unchanged controller. Codex
currently has no native `post-commit` hook event, so the integration uses two
compensating checks:

- `SessionStart` checks freshness for `startup`, `resume`, `clear`, and
  `compact` sources;
- `PostToolUse` for `Bash` and `apply_patch` rechecks live Git state after
  repository activity and reports a commit/HEAD change without parsing or
  trusting the shell command, patch, or response.

The tool hook is not complete interception. A Git mutation performed through an
uncovered tool, another process, or another client may not trigger it;
`SessionStart` is the compensating check. Notify-only mode is the default. In
auto-on-demand mode, a clean stale or missing index may be refreshed only
through `RefreshController` with exact expected HEAD and all V2c-A checks.
Dirty worktrees, identity conflicts, corrupt metadata, failed qualification,
and unsafe paths remain notification-only or fail safe.

GN-FU-01 makes exactness stricter than commit equality. A clean qualified
refresh atomically writes `codex-index-identity.json` below the ignored
`.gitnexus/` derived-index root only after metadata postconditions pass. Later
status and hook checks recompute complete content, including untracked and
ignored paths, and require an exact sidecar match. Missing v1 evidence is
explicitly stale/advisory; dirty tracked, untracked, mixed, detached, or
content-drifted state cannot be reported as exact. Primary `main`, primary
issue branches, linked worktrees, and PR base/head pairs use distinct aliases
bound to checkout, HEAD, and content. Linked-worktree automatic refresh remains
unsupported, and a remote merge still has no local effect until primary
`main` advances locally.

Bind each machine-local hook config to one exact checkout root. A branch in the
primary project directory and a linked worktree have separate worktree identity
digests and must not share or overwrite one index alias. Linked-worktree
automatic refresh remains unqualified and reports that boundary without
touching the primary checkout's index. A remote PR/MR merge does not advance a
local checkout; update the primary checkout first, then let its next
`SessionStart` or completed `Bash`-matched shell/unified-exec event refresh the
clean merged HEAD.

The installer copies inactive examples to
`~/.codex/templates/hooks/gitnexus-v2c-b/`; it does not create or enable a
project hook. Review these sources before materializing machine-local values:

```bash
HOOK_RUNNER=skills/loop-engineering/scripts/gitnexus_hook.py
HOOK_TEMPLATE=templates/hooks/gitnexus-v2c-b/hooks.json.template
CONFIG_TEMPLATE=templates/hooks/gitnexus-v2c-b/config.json.template

./scripts/project-python "$HOOK_RUNNER" \
  --config /absolute/machine-local/gitnexus-v2c-b.json \
  --validate-config
```

Create the active configuration outside the repository as a current-user-owned
regular file that is not group/world writable. Replace every placeholder in
both templates, inspect any existing `.codex/hooks.json` instead of overwriting
it, and keep the active machine-specific hook definition untracked. Project
hooks load only for a trusted project and must be reviewed through `/hooks`
before they run.

To enable auto-on-demand refresh, change `mode` from `notify-only` to
`auto-on-demand` and replace `refresh: null` with:

```json
{
  "gitnexus_home_parent": "/absolute/secure/machine-local/isolated-homes",
  "lock_directory": "/absolute/secure/machine-local/locks",
  "timeout_seconds": 120
}
```

Both directories must already exist outside the repository and be owned by the
current user without group/world write permission. Each eligible refresh creates
a new `0700` isolated home below the configured parent because V2c-A requires a
fresh empty home. The hook does not automatically delete those derived homes;
inspect exact targets and retain or clean them through a separate explicit
operator action. A failed controller run also creates one repository-bound
`0600` `.codex-v2c-b-auto-disabled-<digest>.json` circuit-breaker marker in the
parent. Later hooks notify but do not retry until the operator inspects the
failure and explicitly clears that exact marker. Disable or remove the hook
definition to roll back without deleting the index or changing
V2c-A/no-backend behavior.

Refresh accepts only a clean, directly verifiable worktree boundary with no
tracked path below `.gitnexus/`—including case or normalization aliases that
are missing from the worktree and therefore cannot be compared with
`samefile()`—and a pre-existing `.git/info/exclude` entry for `.gitnexus/`.
Conservative Unicode-normalized, case-folded lexical equivalence rejects those
tracked aliases before the runner executes. It fails closed if GitNexus changes
tracked, untracked, ignored, or protected worktree content; any `.git`
administrative state; repository identity; or qualified metadata. Git probes
and descendants ignore replacement refs, disable repository-local fsmonitor,
hooks, and untracked-cache extensions, reject interactive credential prompts,
ignore system/global Git configuration, and use `GIT_NO_LAZY_FETCH=1` to
prevent implicit promisor remote/helper access. Probe output and time are
bounded. macOS arm64
has live qualification evidence;
Linux coverage in the repository remains deterministic fixture-based
portability evidence. The v0.16.1 release gate separately requires a bounded
released-artifact requalification on Rocky Linux 9.8; that external run does
not grant GitNexus authority or replace repository verification.

The complete-snapshot safety envelope supports at most 250,000 filesystem
entries, directory depth 256, and 512 MiB per regular file, all within the
configured total refresh deadline (120 seconds by default). A repository or
Git packfile outside those bounds is not partially indexed: refresh fails
closed before the runner or rejects adoption, and the operator must use the
no-memory path unless a later driver version is separately qualified for a
wider envelope.

See [docs/loop-state-ledger.md](../../docs/loop-state-ledger.md) for the repo-owned loop state contract.

### Bounded Milestone Slice

Use `project-delivery` when the objective is larger than a single task but still bounded:

```text
Use project-delivery to advance the MVP1 import-validation scope to PR readiness.
Read the repo plan and acceptance criteria first, split the work into safe slices, update docs if behavior changes, run review primitives and required formal gates, and stop before commit, push, PR creation, release, platform comments, or review submissions.
```

This pattern is useful when a maintainer wants Codex to carry a small capability area forward without granting authority to publish or merge.

Use `milestone-continuation` when a bounded milestone should keep advancing across repeated invocations:

```text
Use milestone-continuation for MVP1.
Every time this thread wakes up, read the milestone spec, task manifest, status docs, review evidence, and current git state.
If the current task is incomplete, continue it with the smallest safe action.
If it is complete, choose the next smallest ready task.
Continue until MVP1 is complete or a human gate is reached.
```

The skill defines what to do after each invocation. Runtime cadence, such as a Codex Desktop heartbeat every 5 or 10 minutes, is configured by the active runtime and is not hardcoded in the skill.

### Task Continuation

Use `task-continuation` when a larger bounded task needs the next safe unit of work and a prompt, task brief, continuation prompt, or sequential execution path:

```text
Use task-continuation to choose the next smallest safe task from the repo plan and status files.
Prepare a continuation prompt or task brief if continuation should move to another session or worker, but do not claim that a shared skill can open the session itself.
```

The skill prepares continuation artifacts from durable repository context.
Shared subagents can handle bounded packets when available; opening a separate
user-owned Desktop task or thread remains a runtime-specific control-plane
action.

### Codex CLI Session Handoff

Use `cli-session-handoff` only after `task-continuation` or another shared
orchestrator has already selected the task:

```text
Use cli-session-handoff for the already selected bounded task.
Start one clean Codex CLI session in the exact worktree and sandbox I authorize.
Do not commit, push, open pull requests, merge, perform platform writes, or dispatch another session.
Return the bounded handoff receipt; I will verify the worktree and child result separately.
```

The adapter uses prompt stdin so task text is not placed in process argv,
parses bounded public JSONL events, and supports exact-UUID resume and
non-interactive fork. A real start, resume, or fork is a runtime-state mutation
and requires explicit authority;
offline tests use controlled fake executables and create no Codex session.
The disposable private clone does not inherit a checkout's activated Python
environment. When the repository provides `scripts/project-python`, the child
must use it for Python dependency checks, scripts, evals, and tests; an
unavailable pinned environment blocks verification rather than authorizing a
fallback to bare system Python.
For same-task interactive continuation, it may prepare an exact-UUID
`codex fork` command that reuses the selected existing directory without
creating a Git worktree; executing that fork is also a runtime-state mutation,
while merely preparing the command is not. This manual path is not sent through
the executor.

### Merge Readiness

Use `merge-review` when you want the normal base-to-head merge quality and DoD review:

```text
Use merge-review for main..HEAD.
Check scope alignment, tests, docs, unresolved review findings, and residual risk. Stay read-only.
```

The result is review evidence. It does not grant authority to commit, push, merge, deploy, post platform comments, submit reviews, or perform other external writes.

Use `merge-review-deep` when the diff is high-risk, release-sensitive, or policy-required:

```text
Use merge-review-deep for main..HEAD.
Re-check closure evidence, rollback path, security/privacy, migration safety, and hidden regression risk. Stay read-only.
```

The deep result is still review evidence, not merge authorization.

After a pull request, merge request, or another change request exists, follow the
[exact-head Merge-Review contract](../../policies/exact-head-merge-review-contract.md).
Pre-commit review evidence may be reused when its revision and scope still
apply, but its verdict cannot replace exact-head content review. Content
readiness requires exact repository/base/head/merge-base/range identity,
deterministic offline validation, closed findings, and explicit code ↔
documentation coherence over the complete range. A changed head invalidates
the content verdict.

Content Review and Platform Enforcement are reported separately. Repositories
without a provider profile use `platform_enforcement: NOT_CONFIGURED`; missing
GitHub objects do not block provider-neutral content review.

This repository explicitly opts into the
[GitHub exact-head enforcement profile](../../policies/github-exact-head-enforcement-profile.md)
and therefore also requires the dedicated-App
`Exact-Head Merge Readiness` check. Its trusted default-branch collector binds
the live PR head, base/merge-base/range identity, upstream CI, findings,
threads, strict
JSON receipt digest, and check identity without executing untrusted PR code.
GitHub natively enforces live-head success, strict updates, and resolved
conversations; receipt and finding drift is reprojected after a relevant event
is processed rather than atomically with the Merge click. The check cannot
count itself as upstream CI. GitHub
App setup, ruleset mutation or activation, and merge remain separate human
gates; see [the hosted gate guide](../../docs/exact-head-merge-gate-app.md).

Every ready-for-review pull request must also contain a standalone closing
reference to an open Issue in this repository, for example:

```text
Closes #123
```

Draft pull requests may omit it while being prepared. The repository template
and read-only CI check implement
[the PR-to-Issue linkage policy](../../policies/pull-request-issue-linkage-policy.md).
A valid link provides traceability only; it does not replace verification,
formal review, human approval, merge authority, or completion evidence.

Use `merge-readiness-gate` only when a workflow needs a formal branch readiness gate before PR handoff, merge readiness, or final human approval:

```text
Use merge-readiness-gate for main..HEAD.
Check the plan, diff, tests, and review evidence. Report READY, BLOCKED, or NEEDS HUMAN DECISION. Do not commit, push, merge, deploy, post platform comments, submit reviews, or perform other external writes unless explicitly authorized.
```

The gate is a thin adapter and evidence-and-decision layer: it reports Content
Review, optional Platform Enforcement, overall formal readiness, residual risk,
and the human approval boundary. It is not another merge review primitive and
does not authorize an external write. Repeat provider readback before an
authorized merge only when the selected provider profile requires it.

After a remediation, code review and Security Diff Scan may rerun over the
smallest affected boundary that proves closure, with an explicit rationale for
reused evidence. A changed change-request head always receives a new complete
base-to-head content Merge Review. Repeat provider receipt readback only when
the selected profile requires it. Clean internal stages may advance without an
additional human stop when the next action is read-only or already authorized.

### Codex Desktop Delegated Delivery

Use `desktop-project-delivery` when shared project delivery also needs Desktop
task, thread, worktree, or scheduling controls. Ordinary subagent delegation is
shared and does not require this Desktop adapter:

已授權工作只需要在目前任務隔離 checkout 時，使用
[目前任務的工作樹 reference](../../skills/desktop-project-delivery/references/current-worktree.md)。
`create_worktree` 不建立另一任務、不複製未提交修改、不跑 setup，也不改 cwd
或權限；後續工作明確使用已驗證的回傳目錄。新 task／history fork 保留各自入口。

```text
Use desktop-project-delivery to prepare this feature for PR readiness.
Coordinate implementation and review, integrate the output, run verification, and stop for product ambiguity, destructive actions, external writes, or final merge approval.
```

CLI fallback: use `project-delivery`, `project-orchestrator`, prompts, task briefs, continuation prompts, or a sequential execution path; run review primitives after the fallback produces changed files or evidence; and use formal gates only at commit readiness, PR readiness, merge readiness, or explicit repo-policy gates. See [docs/runtime-compatibility.md](../../docs/runtime-compatibility.md) for the Desktop-to-CLI fallback mapping.

Use `desktop-thread-delegation` only after shared orchestration has selected a
bounded handoff and the user explicitly wants a separate Desktop task or
thread:

```text
Use desktop-thread-delegation for the bounded task already selected by shared orchestration.
Choose only whether that selected task continues here or moves to a new Desktop task/thread/worktree.
Prepare the handoff prompt and create the separate Desktop task only when that action is explicitly authorized.
If thread creation is unavailable, return the prompt for me to paste manually.
Keep review, commit, PR, merge, platform comments, and other external writes behind explicit authorization.
```

The main thread remains responsible for integrating returned work, checking the diff, running verification, and enforcing review or merge gates.

Use `desktop-sidebar-organization` separately when the user explicitly asks to
create or rename a sidebar section, move an exact task/project, or prepare a
reorder/delete action. The skill discovers exact IDs from the registry needed
for that action, prepares a dry-run plan, validates the
callable response, and reads the result back. It never treats titles or
summaries as identity, never substitutes a queued `clientThreadId` for a ready
`threadId`, and never uses task creation or navigation as a fallback. An explicit
reversible rename/move/reorder request remains authorized after target resolution;
complete-list membership must still match. Delete retains its destructive human
gate, and changed scope or ambiguous effects require a decision. Tests and CI use only
synthetic contract evidence and perform no live sidebar mutation.

排序偏好與分組使用按需的
[sidebar preferences reference](../../skills/desktop-sidebar-organization/references/preferences.md)。
排序設定共用於 Codex／Work；分組只改已確認且可觀察的 surface。
只傳指定欄位、保留省略值，已符合則 no-op；不為 reorder 自動改偏好。

The active runtime contract is [docs/native-runtime-capabilities.md](../../docs/native-runtime-capabilities.md).
最新維護的比對見
[Codex runtime compatibility evidence (2026-10-14)](../../docs/codex-runtime-compatibility-evidence-2026-10-14.md)：
修正 Desktop 排序的允許值與別名，以及共享 profile／繼承 sandbox 證據；
未知 parent 不再推定唯讀就緒。CLI 與 Desktop 保持獨立入口；本次不直接
發行包含其他未發布候選的小版本。前次
[Codex runtime compatibility evidence (2026-09-29)](../../docs/codex-runtime-compatibility-evidence-2026-09-29.md)：
依偏好與隔離需求選擇 checkout，校正 Desktop 新任務 local 預設、目前任務
worktree 的非同步／起點契約，以及 fork 可能包含中斷回合的語意；CLI 的
來源 checkout 選擇與 executor private clone 邊界分開。前次
[Codex runtime compatibility evidence (2026-09-25)](../../docs/codex-runtime-compatibility-evidence-2026-09-25.md)：
補上 Desktop sidebar 偏好契約、目標 surface 觀測及不重送的讀回規則，
CLI／Desktop 獨立入口與共享層保持不變。前次
[Codex runtime compatibility evidence (2026-09-24)](../../docs/codex-runtime-compatibility-evidence-2026-09-24.md)：
補齊混合 backing kind 的 source／host 分流與跨任務面板 queued 語意，
保留 CLI／Desktop 獨立入口和共享分層；本 repository 的 Issue-first 與
GitNexus 維護順序獨立記錄於 [CONTRIBUTING.md](../../CONTRIBUTING.md)。
前次
[Codex runtime compatibility evidence (2026-09-19)](../../docs/codex-runtime-compatibility-evidence-2026-09-19.md)：
Desktop sidebar 支援選填的內建 headings 排序，並補上目前任務的 worktree
契約與 CLI dashboard 刪除分類；CLI executor 與共享完成語意維持不變。
前次
[Codex runtime compatibility evidence (2026-09-17)](../../docs/codex-runtime-compatibility-evidence-2026-09-17.md)。
它分開記錄 Desktop 26.911.61220 build 9647、bundled CLI 0.155.0-alpha.2.6
與 standalone CLI 0.154.0，並核對公開 help、callable schema 及唯讀 registry
回傳；沒有發現需要修改 CLI／Desktop 獨立入口或共享分層的差異。
兩個 CLI 的 `codex mcp-server --help` 都只回傳 root usage，不能視為該命令
仍受支援；外部 MCP client 設定、connectors 與原生 Desktop 工具是不同介面。
[2026-09-16 紀錄](../../docs/codex-runtime-compatibility-evidence-2026-09-16.md) 與更早
證據保留原貌。本次未重跑 live start/resume/fork 或遠端 caller，不能據此
宣稱先前的 process-tracking 限制已修復。
Use only a callable exposed by the current runtime, validate its target and
response at the call site, and preserve the same CLI fallback. The
Desktop Runtime Wrapper V1 is retired and provides no runnable or importable
integration path. Current behavior is owned by the
[Native Runtime Capability Contract](../../docs/native-runtime-capabilities.md) and
the documented active runtime callable; validate each action's authority,
target, and response at the call site. The [V1 retirement record](../../docs/desktop-runtime-wrapper-v1-deprecation.md)
and [historical plan](../../docs/desktop-runtime-wrapper-v1-plan.md) are
non-executable context only.

After an authorized Desktop `create_thread`, emit the current runtime's
created-task UI directive with the returned ready `threadId` or queued
`clientThreadId`. Keep dispatch, UI registration, exact-ID registry
observation, explicit navigation, sidebar visibility, and repository completion
separate. A stale sidebar is not authority to create a duplicate task, and
pinning changes placement rather than registration.

Choose the Desktop action from the handoff intent: use a same-directory
`fork_thread` for the same task, conversation history, and existing
checkout/worktree; use a worktree `fork_thread` for the same task and conversation
history when a newly isolated checkout is required. Forks may include an
interrupted active turn; re-read operation results and writer ownership before
continuing rather than assuming copied history proves completion. For a fresh task use
`create_thread` with the exact project
ID and a concise non-empty safe `title` derived from the user-approved objective.
Ordinary descriptive titles are allowed; exclude sensitive details and use a
neutral generic title such as `Project task` when needed. A
Git or non-Git project defaults to `local`. Shared orchestration weighs user/repo
preferences and isolation needs, explaining a departure from the preference.
The active `create_thread` callable permits a worktree only on an explicit user
request for a Git project; that operation-specific constraint does not impose a
universal confirmation gate on CLI/Desktop checkout selection.
`projectless` remains limited to
intentional non-project work. In a worktree, run repository verification
through its tracked environment resolver (this repository uses
`./scripts/project-python`) or stop when the pinned environment is unavailable.
Omit worktree `startingState` for the project default branch. Use
`working-tree` only for an explicitly requested current checkout including
uncommitted changes; a branch state requires the exact requested `branchName`,
and `create-branch` is allowed only for that exact explicitly requested new
name.

When the user explicitly requests a thread share, the Desktop adapter may use
the exposed `share_thread` callable only after previewing the exact thread,
deriving the account/workspace audience from public product context, and asking
the user to confirm review of the complete thread for sensitive material.
Recent, truncated, or paginated reads are insufficient by themselves. The link
is an immutable read-only snapshot and does not follow later
thread changes. Link creation, delivery, revocation through ChatGPT data
controls, and repository completion are separate states; the adapter must not
claim automatic rollback when the callable exposes creation only.

## Runtime Compatibility

| Label | Meaning |
| --- | --- |
| `shared` | Works in Codex CLI and Codex Desktop with ordinary repository files and shell/git inspection. |
| `cli` | Designed primarily for Codex CLI. Desktop may use the same steps manually or through an equivalent thread. |
| `desktop` | Requires Desktop user-owned task, thread, worktree, UI, or scheduling control. |
| `plugin-dependent` | Requires an installed plugin, connector, or platform tool. The skill must name the dependency. |

The canonical Code Mode batching and concurrency contract is
[Code Mode Tool Orchestration Policy](../../policies/code-mode-tool-orchestration-policy.md).
Relevant skills reference that single source; filesystem installation places it
at
`${CODEX_TEMPLATES_DIR:-$HOME/.codex/templates}/orchestration/policies/code-mode-tool-orchestration-policy.md`.

<a id="skills-and-workflows"></a>
## Skills

| Skill | Runtime | Purpose |
| --- | --- | --- |
| `loop-engineering` | shared | Explicitly selected or repo-required durable loop; uses production decisions, current evidence and scoped phase skills. |
| `memory-audit` | shared | 單專案 MG1 唯讀盤點、有界報告、可信 host factory／dispatch 與獨立授權 lifecycle provider、[advisory 預檢／隔離 canary](../../skills/loop-engineering/references/memory-audit-preflight.md)、[固定 synthetic 操作 pilot](../../skills/loop-engineering/references/memory-audit-pilot.md)、[synthetic add/update/restore/stop/resume 操作入口](../../skills/loop-engineering/references/memory-maintenance-pilot.md)；production adapter 仍未啟用。 |
| `memory-maintenance` | shared | [單次受控維護入口](../../skills/loop-engineering/references/memory-maintenance-entry.md) 與 [固定 operator CLI](../../skills/loop-engineering/references/memory-maintenance-local.md)：五操作共用核心，隔離 qualified runtime、逐次 source／環境／preview 接受，可由 human 或明確受使用者委派的 agent 操作，actor evidence 分別記錄；root 首用／enable／disable、容量不足安全拒絕，無完整 MG1 或滿庫 stop 保證。通用 CLI／Desktop 無可信 dispatch 時仍 unavailable。 |
| `cli-session-handoff` | cli | Start, resume, fork, or clean non-interactive fresh-continue one authorized bounded CLI session, or prepare one exact manual interactive fork, after shared orchestration selects the handoff. |
| `planning` | shared | Produce scoped implementation plans with assumptions, risks, DoD, and verification. |
| `milestone-continuation` | shared | Continue a bounded milestone across repeated invocations by checking task completion, choosing the next ready task, and stopping at human gates. |
| `project-delivery` | shared | Carry a bounded delivery objective through discovery, plan, implementation, review, docs sync, and PR readiness or the next human gate. |
| `project-orchestrator` | shared | Route bounded work across planning, implementation, review, continuation, handoff, or human gates. |
| `implementation-slice` | shared | Implement a bounded change after read-only inspection, then verify and inspect the diff. |
| `docs-update` | shared | Update user or project docs from code, specs, and verified behavior. |
| `dev-retro` | shared | Current-user explicit-only retrospective; checks existing rules and proposes improvements without writes. Conditional lesson candidates do not activate it. |
| `code-review` | shared | Normal user-facing entry point for routine read-only review of code or mixed diffs. |
| `code-review-deep` | shared | Higher-scrutiny review for security, packaging, data, migration, or cross-module risk. |
| `docs-review` | shared | Normal user-facing entry point for read-only review of docs-only or docs-dominant changes. |
| `merge-review` | shared | Normal user-facing entry point for base-to-head merge quality and DoD review evidence. |
| `merge-review-deep` | shared | Higher-scrutiny merge review evidence for high-risk, release-sensitive, or policy-required changes. |
| `code-review-gate` | shared | Thin formal gate adapter that routes to `code-review` or `code-review-deep` before commit, PR, or merge readiness. |
| `docs-review-gate` | shared | Thin formal gate adapter around `docs-review` before commit, PR, or merge readiness. |
| `merge-readiness-gate` | shared | Thin formal branch readiness evidence-and-decision layer before PR handoff, merge readiness, or final human approval. |
| `review-artifact-cleanup` | shared | Dry-run first cleanup workflow for review artifacts. |
| `closure-triage` | shared | Select the next smallest safe packet from repo policy, project overlays, and current state. |
| `task-continuation` | shared | Select the next safe task and prepare a continuation prompt or task brief from durable project context. |
| `desktop-project-delivery` | desktop | Thin Desktop UX adapter over shared project delivery. |
| `desktop-thread-delegation` | desktop | Control a user-authorized Desktop task/thread/worktree handoff selected by shared orchestration. |
| `desktop-sidebar-organization` | desktop | Plan and validate explicitly authorized sidebar organization by exact identity with fail-closed readback. |
| `desktop-spec-plan-gate` | desktop | Deprecated compatibility alias; new workflows use shared `planning`. |
| `desktop-implementation-gate` | desktop | Deprecated compatibility alias; new workflows use shared review primitives and formal gates. |
| `desktop-pr-merge-gate` | desktop | Deprecated compatibility alias; new workflows use shared `merge-readiness-gate`. |

## Workflows

- `workflows/loop-engineering-workflow.md`
- `workflows/implementation-workflow.md`
- `workflows/review-workflow.md`
- `workflows/merge-readiness-workflow.md`
- `workflows/desktop-delivery-workflow.md`

Shared orchestration templates include loop engineering specs, repo-owned loop state ledgers, loop iteration reports, loop handoff prompts, task claim/lease templates, task briefs, task manifests, next-session prompt templates, current task summaries, project specs, implementation plans, closure triage overlays, task continuation reports, integration review reports, and orchestrator gate reports.

## Examples

- [Basic implementation](../../examples/basic-implementation.md)
- [Code review](../../examples/code-review.md)
- [Docs review](../../examples/docs-review.md)
- [Loop engineering](../../examples/loop-engineering.md)
- [Orchestrated review closure](../../examples/orchestrated-review-closure.md)
- [Multi-step maintenance](../../examples/multi-step-maintenance.md)
- [Milestone continuation](../../examples/milestone-continuation.md)
- [Task continuation](../../examples/task-continuation.md)
- [CLI session handoff](../../examples/cli-session-handoff.md)
- [Desktop thread delegation](../../examples/desktop-thread-delegation.md)
- [Runtime adapter boundary](../../examples/runtime-adapter-boundary.md)
- [Language verification](../../examples/language-verification.md)
- [GitHub workflow guidance](../../examples/github-workflow-guidance.md)
- [Merge review and readiness](../../examples/merge-review.md)
- [Desktop project delivery](../../examples/desktop-project-delivery.md)

See `docs/roadmap.md` for the near-term public roadmap.
The release-notes file derived from the source/package version is candidate
preparation only. GitHub tag and Release metadata provide publication truth.
`docs/release-notes-v0.18.2.md` and `docs/release-notes-v0.18.1.md` are
preserved as point-in-time candidate records;
`docs/release-notes-v0.18.0.md`, `docs/release-notes-v0.17.1.md`, `docs/release-notes-v0.17.0.md`, `docs/release-notes-v0.16.3.md`, `docs/release-notes-v0.16.2.md`, `docs/release-notes-v0.16.0.md`, `docs/release-notes-v0.15.1.md`, and `docs/release-notes-v0.15.0.md` record published releases;
`docs/release-notes-v0.14.2.md`, `docs/release-notes-v0.14.1.md`, `docs/release-notes-v0.14.0.md`, `docs/release-notes-v0.13.0.md`, `docs/release-notes-v0.12.1.md`,
`docs/release-notes-v0.12.0.md`, and
`docs/release-notes-v0.1.0.md` remain historical point-in-time records.

<a id="installation-reference"></a>
## Installation

Choose exactly one distribution path for a Codex profile.

### Universal plugin

The repo-scoped marketplace at `.agents/plugins/marketplace.json` points to the
narrow generated package at `plugin/codex-dev-skills/`, not the checkout root.
The package contains the manifest, tracked skills, allowlisted shared
resources, review scripts and reviewer profiles. Canonical sources include
`skills/`, `policies/`, `templates/`, `docs/`, `scripts/` and `agent-profiles/`. Run
`./scripts/project-python scripts/sync-plugin-package.py --write` after changing
packaged sources and verify parity without `--write`. This prevents ignored or
untracked checkout state from entering the Codex plugin cache: verification
rejects every extra file, directory, symlink, or special entry anywhere under
the package root, in addition to checking canonical bytes and file modes. In
the ChatGPT desktop app, use the repository marketplace source.
In Codex CLI, configure this checked-out marketplace and install the plugin:

```bash
codex plugin marketplace add .
codex plugin add codex-dev-skills@codex-dev-skills-local
codex plugin list --json
```

Start a new chat/session after installation. Do not also run the filesystem
installer for the same profile. `/plugins` is the interactive CLI browser;
plugin installation remains runtime configuration and does not expand workflow
authority.

### Filesystem installer

Start with [Quick Start](#quick-start) for the recommended `--native`
installation. The individual commands below are separate choices.

`./install.sh install --all` installs every non-opt-in group, including Desktop-only workflows; `codex-agent-profiles` remains excluded. Use it only when you want the Desktop group installed too.

For practical installer troubleshooting across install, diff, update, and uninstall flows, see [docs/troubleshooting.md](../../docs/troubleshooting.md).

Install only shared review gates:

```bash
./install.sh install shared-review-gates
```

Install CLI-compatible review workflows:

```bash
./install.sh install codex-review-workflow
```

Install CLI-compatible loop and delivery workflows:

```bash
./install.sh install codex-delivery-workflow
```

Install the CLI-only live session handoff adapter:

```bash
./install.sh install codex-cli-session-handoff
```

The installed Loop Engineering YAML CLI has one explicit Python dependency.
Install it into the Python environment that will run `loopctl.py`:

```bash
python3 -m pip install -r ~/.agents/skills/loop-engineering/requirements.txt
```

When `CODEX_DEV_SKILLS_TARGET=legacy` is used, replace `~/.agents/skills` with
`~/.codex/skills`. The installer reports this prerequisite but does not
silently modify the user's Python environment. `loopctl.py --help` remains
available before the dependency is installed; YAML commands fail closed with
the same installation instruction.

Install Codex Desktop delivery workflows:

```bash
./install.sh install desktop-delivery-workflow
```

Check installed state and local differences:

```bash
./install.sh status
./install.sh diff --native
```

For a single group, use `./install.sh diff shared-review-gates`, for example.
For broader coverage, run the following command.

```bash
./install.sh diff --all
```

`./install.sh diff --all` checks every non-opt-in group, including Desktop-only workflows; `codex-agent-profiles` remains excluded.

After you check the target and differences, use `./install.sh update --native`
to update the three shared groups. A same-version update retains other groups.
A version change must cover every managed group. If the selection omits one,
stop and check the [update scope](../troubleshooting.md) before proceeding.

`./install.sh update --all` updates every normal group, including Desktop-only workflows,
and preserves any already-managed profile opt-in. It does not newly install profiles.
Use it only when that full managed scope is intentional.

Uninstall is destructive because it removes installed Codex skills and templates for the selected group. It requires explicit confirmation:

```bash
./install.sh uninstall shared-review-gates --yes
```

Use the same target mode that was used to install the group. For a legacy installation:

```bash
CODEX_DEV_SKILLS_TARGET=legacy ./install.sh uninstall shared-review-gates --yes
```

Installer scope:

- New installations use the documented Codex user-skill discovery location at `~/.agents/skills/<skill>/`.
- Existing legacy installations remain available through `CODEX_DEV_SKILLS_TARGET=legacy`, which targets `~/.codex/skills/<skill>/`; the installer does not silently move or delete either installation.
- Codex templates are installed to `~/.codex/templates/...`.
- Custom `CODEX_SKILLS_DIR` or `CODEX_TEMPLATES_DIR` overrides require `CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS=YES`.
- The installer refuses symlink target roots and symlink target paths before install, update, diff, or uninstall.
- Install preflight requires an exact target-bound inventory for existing
  managed artifacts. It refuses unknown/imported artifacts, including identical
  copies; a matching source is not ownership evidence.
- Managed skill installation, update and removal require an empty
  `installed` array from `codex plugin list --json` for the selected profile.
  Any installed plugin, unknown inventory or competing skill declaration
  blocks the transaction. See [skill source checks](../installer-source-integrity.md#skill-source-checks).
- Fresh installs and forced replacements normalize installed skill directories
  to `0700`, regular files to `0600`, and source-executable files to `0700`.
  This applies to custom/project targets too and can remove other local
  accounts' read access. Existing unsafe paths fail closed; the installer does
  not silently repair them with `chmod`.
- Installer state is stored under `~/.local/state/codex-dev-skills` unless `XDG_STATE_HOME` changes it.
- State records source revision/version/Core, canonical roots, groups and per-file
  SHA-256/executable-bit inventory, plus compatible operation history. It contains
  local paths; do not publish it as a public runtime artifact.
- The installer never overwrites `~/.codex/AGENTS.md`.

Use only one skill installation target for this pack in a given Codex profile.
Installing the same skill names into both `~/.codex/skills` and
`~/.agents/skills`, importing another copy, or activating the universal plugin
beside a filesystem install can produce duplicate selectors. The installer
does not remove, migrate, or rewrite imported/plugin state automatically.

<a id="verification-reference"></a>
## Verification

Run the repository hygiene check before proposing a release or PR:

```bash
# The resolver fails closed unless the tracked .python-version is honored.
./scripts/project-python --version
./scripts/project-python -c 'import sys, yaml; print(sys.executable); print(yaml.__version__)'
./scripts/validate-repo.sh
```

This validates catalog/release consistency, required skill metadata, runtime
labels, symlink safety, structured loop YAML, event/transition behavior,
workflow eval thresholds, the maintained focused unit groups, the exact test
shard inventory, and public hygiene checks. The zero-argument command remains
backward compatible and includes all direct eval acceptance scripts.

The nine shards in `tests/test-shards.yaml` cover each unittest case once.
Use the project interpreter to check the inventory, list the shard IDs,
or rerun one shard.

```bash
./scripts/project-python scripts/test-shards.py validate
./scripts/project-python scripts/test-shards.py list
./scripts/project-python scripts/test-shards.py run <shard-id>
```

Each shard runs in a separate process. The runner passes the `selectors`
to unittest in manifest order and reports the ten slowest cases. The
`w00-bridge` shard runs only `tests.test_pr_text_native_bridge`. Add each
new test module to one shard. Whole-module selectors include new cases
automatically.

Only `tests.test_installer_source_integrity` and
`tests.test_installer_fault_boundaries` use individual case IDs. When you
add, rename, or remove a case in either module, update the manifest in the
same change. Keep each class in one contiguous block per shard, in unittest
method order. Planning checks declarations without importing tests. Run
`./scripts/project-python -B -m unittest tests.test_test_shards` to compare
the case IDs with unittest discovery and check the fixture lifecycle.

Each class that inherits from `InstallerFixture` creates its own historical
clone in each shard where it runs.
If you change a shared fixture, check that each case still has private
state and leaves the clone unchanged. Run all affected shards, including
`w07` for `tests.test_installer_transitions`. Changes to the common
`InstallerFixture` affect all eight shards from `w01` through `w08`.
The per-job timeout and aggregate success requirements are unchanged.

Use these verification tiers:

1. Run exact focused test modules for the changed behavior.
2. Use changed paths, dependency evidence, and optional GitNexus impact
   analysis to select every affected shard. GitNexus evidence does
   not prove absence of impact.
3. Run the affected shards plus repository-wide checks without duplicating
   the validator's focused unit groups.
4. Before PR readiness, run every shard. Hosted CI always runs the complete
   matrix and exposes exactly one required aggregate context,
   `Validate repository`; individual shard names are diagnostic and are not
   ruleset contracts.

Repository Validation starts on `opened`, `reopened`, and `synchronize`.
Marking a draft ready does not start another full matrix for the same head.
The trusted readiness controller still handles `ready_for_review` and checks
the latest full run for the live PR head, together with the current receipt
and other required evidence. An absent run, a pending run, or a newer failed
run remains blocking; an earlier success cannot replace it. A changed head
still requires its own CI and complete base-to-head Merge Review. This does
not introduce selective tests or a new guarantee about a run's original base.

The ready-trigger change and its sole-new workflow policy pin must land
together, after a separately reviewed trusted bridge admits the exact rollout
PR and old/new workflow blobs. The PR-head policy is candidate content, not
the authority for its own admission. After merge the ordinary policy contains
only the new pin; no separate cleanup PR is required. Hosted execution-source
and same-head ready behavior require actual platform validation, not just
offline workflow tests.

The local complete equivalent is:

```bash
./scripts/validate-repo.sh --skip-unit-tests
./scripts/project-python scripts/test-shards.py run-all
```

`--skip-unit-tests` omits only the embedded unit-test groups; hygiene,
catalog/installer/version consistency, plugin parity, validators, and direct
eval acceptance checks still run. It is the CI orchestration mode, not a
weaker structural check. Unknown, duplicate, extra, and positional arguments
fail before validation begins. The validator rejects symlinked test files,
duplicate, unknown, or unassigned selectors, and unsupported case splits.
Ordinary documentation or contract changes may use focused tests plus
affected shards and rely on exact-head CI
for the complete matrix. Runtime, installer, security, and release-sensitive
changes should run the checks-only orchestration and `run-all` locally; the
exact-head workflow repeats all shards before the aggregate can succeed.

PyYAML is the only Python runtime dependency and is required by the structured
ledger commands.
The repository pins Python 3.12.9 with `.python-version`.
`scripts/project-python` selects `CODEX_PROJECT_PYTHON`, a repository `.venv`,
`pyenv`, or an already-correct `python3`, in that order, and rejects a version
mismatch. This makes saved checkouts, Desktop worktrees, CLI disposable clones,
and CI use the same interpreter contract. If the PyYAML preflight fails, inspect
the selected project environment before installing anything. Never copy a
`.venv` into a worktree or install through a different interpreter; only after
confirming the resolved environment genuinely lacks the dependency, use
`./scripts/project-python -m pip install -r requirements.txt`.

For tag, release notes, and PR readiness checks, see [docs/release-readiness.md](../../docs/release-readiness.md).

## Included Scope

This repository includes public software development workflows for:

- planning and implementation
- loop engineering for bounded objectives
- backend-neutral external memory validation and conformance without a backend
- docs updates and docs review
- code review and deep code review
- orchestrated review closure and formal review gates
- merge readiness gates
- delegated delivery
- Codex Desktop orchestration
- shared CLI/Desktop policies and templates

## Excluded Scope

This repository intentionally does not include:

- legacy non-Codex workflows
- presentation or PPTX workflows
- unverified frontend UI workflow packs
- knowledge, Obsidian, or vault capture workflows
- private runtime state, local application state, logs, local databases, machine-specific config, credentials, or private paths

## Contribution Guidelines

本 repository 的必要順序、索引刷新與交付邊界見
[維護流程](../../CONTRIBUTING.md)。此文件不屬於安裝 catalog 或 plugin。

Contributions should keep the repository public, runtime-compatible, and low-surprise:

- keep skill names clear to external users
- mark runtime compatibility in every skill and README table
- keep review mode read-only unless the user explicitly asks to fix
- avoid private paths, local runtime files, credentials, and machine-specific assumptions
- separate facts from inference
- include verification steps for workflow changes

## Safety And Privacy

Never add credentials, private keys, local runtime files, logs, local databases, app state, or machine-specific config. When a workflow discusses sensitive data, keep examples generic and never include real values.

## Memory M1 local opt-in pilot

Version `0.23.0` adds `memory-m1-local-pilot/v1`: an explicit, default-off,
local/manual/CI-only advisory façade. It reuses the existing SQLite/FTS5 M1,
V2b, and M0 contracts; it does not add an external LLM or embedding API, vector
database, provider/MCP adapter, daemon, service, scheduler, hook, automatic
recall/write, raw chat/log storage, or physical purge. Synthetic qualification
is not real efficacy and awaits a human decision.

<a id="content-crosswalk"></a>
## 內容對照 / Content crosswalk

基線為 [README at 29f6c53](https://github.com/jeffery777/codex-dev-skills/blob/29f6c53d9dc61bec2969c02f603cc130d2acbc51/README.md)，
1784 行、101509 bytes、SHA-256 `a50e75ef9065ee8c276f103e561cd1c3181ff495e10be6a9be2f733bef545d42`。
下表覆蓋每個舊章節的本文範圍；全部 31 個舊 anchors 仍在 README。
本頁保留原文細節、58 個 fenced blocks（54 個不同 body）、命令與 IDs；
相對連結依新目錄改寫。README 改為兩語等價的入口摘要，深層規範仍指回原權威來源。

The table covers every original section's text range. All 31 old anchors stay
in README. This reference retains the detailed source text, all 58 fenced
blocks (54 unique bodies), commands and identifiers, with relative links
rebased. README supplies equivalent bilingual onboarding; normative sources
retain authority. Counts/hashes help check completeness but do not prove
semantic or runtime equivalence.

已核對的本文修正 / Verified prose corrections: replace the obsolete “eleven
profile destinations” count with “all declared profile destinations”; clarify
that install/diff/update `--all` exclude opt-in profiles. Native-first notes
clarify selection only; no code, routing default, permissions, package or
runtime qualification changes. Badges/license and reader-facing summaries
remain in README; historical facts below remain point-in-time records.

| 舊章節／行 / Original section and lines | 新入口 / README | 完整細節 / Full detail |
| --- | --- | --- |
| codex-dev-skills · 1–141 | [#codex-dev-skills](../../README.md#codex-dev-skills) | [Reference](#historical-introduction) |
| Who It Is For · 142–148 | [#who-it-is-for](../../README.md#who-it-is-for) | [Reference](#who-it-is-for) |
| Quick Start · 149–471 | [#quick-start](../../README.md#quick-start) | [Reference](#quick-start) |
| How Projects Use These Skills · 472–485 | [#how-projects-use-these-skills](../../README.md#how-projects-use-these-skills) | [Reference](#how-projects-use-these-skills) |
| Usage Examples · 486–489 | [#usage-examples](../../README.md#usage-examples) | [Reference](#usage-examples) |
| Focused Implementation · 490–500 | [#focused-implementation](../../README.md#focused-implementation) | [Reference](#focused-implementation) |
| Choosing An Entry Point · 501–538 | [#choosing-an-entry-point](../../README.md#choosing-an-entry-point) | [Reference](#choosing-an-entry-point) |
| CLI And Desktop Entry Paths · 539–589 | [#cli-and-desktop-entry-paths](../../README.md#cli-and-desktop-entry-paths) | [Reference](#cli-and-desktop-entry-paths) |
| Routine Code Review · 590–603 | [#routine-code-review](../../README.md#routine-code-review) | [Reference](#routine-code-review) |
| Routine Documentation Review · 604–618 | [#routine-documentation-review](../../README.md#routine-documentation-review) | [Reference](#routine-documentation-review) |
| Orchestrated Review Closure · 619–629 | [#orchestrated-review-closure](../../README.md#orchestrated-review-closure) | [Reference](#orchestrated-review-closure) |
| GPT-6 Daily Routing · 630–638 | [#gpt-6-daily-routing](../../README.md#gpt-6-daily-routing) | [Reference](#gpt-6-daily-routing) |
| Loop Engineering · 639–1148 | [#loop-engineering](../../README.md#loop-engineering) | [Reference](#loop-engineering) |
| Bounded Milestone Slice · 1149–1171 | [#bounded-milestone-slice](../../README.md#bounded-milestone-slice) | [Reference](#bounded-milestone-slice) |
| Task Continuation · 1172–1185 | [#task-continuation](../../README.md#task-continuation) | [Reference](#task-continuation) |
| Codex CLI Session Handoff · 1186–1213 | [#codex-cli-session-handoff](../../README.md#codex-cli-session-handoff) | [Reference](#codex-cli-session-handoff) |
| Merge Readiness · 1214–1293 | [#merge-readiness](../../README.md#merge-readiness) | [Reference](#merge-readiness) |
| Codex Desktop Delegated Delivery · 1294–1425 | [#codex-desktop-delegated-delivery](../../README.md#codex-desktop-delegated-delivery) | [Reference](#codex-desktop-delegated-delivery) |
| Runtime Compatibility · 1426–1440 | [#runtime-compatibility](../../README.md#runtime-compatibility) | [Reference](#runtime-compatibility) |
| Skills · 1441–1472 | [#skills](../../README.md#skills) | [Reference](#skills) |
| Workflows · 1473–1482 | [#workflows](../../README.md#workflows) | [Reference](#workflows) |
| Examples · 1483–1510 | [#examples](../../README.md#examples) | [Reference](#examples) |
| Installation · 1511–1514 | [#installation](../../README.md#installation) | [Reference](#installation) |
| Universal plugin · 1515–1540 | [#universal-plugin](../../README.md#universal-plugin) | [Reference](#universal-plugin) |
| Filesystem installer · 1541–1661 | [#filesystem-installer](../../README.md#filesystem-installer) | [Reference](#filesystem-installer) |
| Verification · 1662–1733 | [#verification](../../README.md#verification) | [Reference](#verification) |
| Included Scope · 1734–1748 | [#included-scope](../../README.md#included-scope) | [Reference](#included-scope) |
| Excluded Scope · 1749–1758 | [#excluded-scope](../../README.md#excluded-scope) | [Reference](#excluded-scope) |
| Contribution Guidelines · 1759–1772 | [#contribution-guidelines](../../README.md#contribution-guidelines) | [Reference](#contribution-guidelines) |
| Safety And Privacy · 1773–1776 | [#safety-and-privacy](../../README.md#safety-and-privacy) | [Reference](#safety-and-privacy) |
| Memory M1 local opt-in pilot · 1777–1784 | [#memory-m1-local-opt-in-pilot](../../README.md#memory-m1-local-opt-in-pilot) | [Reference](#memory-m1-local-opt-in-pilot) |

<details>
<summary>58 段原始 fenced blocks 對照 / Original fenced-block inventory</summary>

每段 body 原樣保留，以下 SHA-256 prefix 只供人類核對，非 runtime digest。
Each body is unchanged. Prefixes below are human checks, not runtime digests.

| Block | 原行 / Lines | Reference section | SHA-256 prefix |
| --- | --- | --- | --- |
| 1 | 153–155 | [#quick-start](#quick-start) | `33ca27dfe8b4c6f0` |
| 2 | 159–161 | [#quick-start](#quick-start) | `555501c803244059` |
| 3 | 165–167 | [#quick-start](#quick-start) | `a338c09d7a9d5ebf` |
| 4 | 172–174 | [#quick-start](#quick-start) | `1e3bf1b898f15a96` |
| 5 | 180–184 | [#quick-start](#quick-start) | `55948b64c4b1cc0a` |
| 6 | 196–216 | [#quick-start](#quick-start) | `a3060fc1b28202db` |
| 7 | 235–242 | [#quick-start](#quick-start) | `5f05a739c76f307a` |
| 8 | 247–256 | [#quick-start](#quick-start) | `702db7fe79df26d6` |
| 9 | 270–281 | [#quick-start](#quick-start) | `fee92a3eca44a8a8` |
| 10 | 303–306 | [#quick-start](#quick-start) | `faaf681013db93b0` |
| 11 | 313–320 | [#quick-start](#quick-start) | `0bd6936c5b9ff2b4` |
| 12 | 385–388 | [#quick-start](#quick-start) | `6fee8a376575f503` |
| 13 | 392–399 | [#quick-start](#quick-start) | `0dc15d31a3921895` |
| 14 | 451–460 | [#quick-start](#quick-start) | `b47a7834f827b295` |
| 15 | 464–466 | [#quick-start](#quick-start) | `f4d9a2adc6f57a94` |
| 16 | 494–497 | [#focused-implementation](#focused-implementation) | `a5b024daeb2dbacc` |
| 17 | 594–597 | [#routine-code-review](#routine-code-review) | `9513a996f105749d` |
| 18 | 611–614 | [#routine-documentation-review](#routine-documentation-review) | `d1738d8ec93a9df6` |
| 19 | 623–626 | [#orchestrated-review-closure](#orchestrated-review-closure) | `16ab4f588393af2f` |
| 20 | 645–650 | [#loop-engineering](#loop-engineering) | `42b234996145c696` |
| 21 | 669–673 | [#loop-engineering](#loop-engineering) | `b83d7a9006207ddc` |
| 22 | 695–702 | [#loop-engineering](#loop-engineering) | `b603887c79704a3a` |
| 23 | 706–718 | [#loop-engineering](#loop-engineering) | `1016803354f94cff` |
| 24 | 739–744 | [#loop-engineering](#loop-engineering) | `aa42fa9629eede79` |
| 25 | 757–766 | [#loop-engineering](#loop-engineering) | `1706d7c5183e2a63` |
| 26 | 776–784 | [#loop-engineering](#loop-engineering) | `0a3a24ba6bc8e5b7` |
| 27 | 796–806 | [#loop-engineering](#loop-engineering) | `490a3b3cf8547628` |
| 28 | 823–828 | [#loop-engineering](#loop-engineering) | `dc6268df06c41e2e` |
| 29 | 849–852 | [#loop-engineering](#loop-engineering) | `2a564ffabcfe5ef9` |
| 30 | 927–948 | [#loop-engineering](#loop-engineering) | `3c25fd908a7b920f` |
| 31 | 955–973 | [#loop-engineering](#loop-engineering) | `0c837d069bfaa023` |
| 32 | 1080–1088 | [#loop-engineering](#loop-engineering) | `18844e2be68b481a` |
| 33 | 1100–1106 | [#loop-engineering](#loop-engineering) | `5c6bab590aa23ca6` |
| 34 | 1153–1156 | [#bounded-milestone-slice](#bounded-milestone-slice) | `6ac105f02245c13e` |
| 35 | 1162–1168 | [#bounded-milestone-slice](#bounded-milestone-slice) | `915022ef4be92e2b` |
| 36 | 1176–1179 | [#task-continuation](#task-continuation) | `ad0813260ee551ed` |
| 37 | 1191–1196 | [#codex-cli-session-handoff](#codex-cli-session-handoff) | `08303e7e47bfa0de` |
| 38 | 1218–1221 | [#merge-readiness](#merge-readiness) | `186810f3242dd3a2` |
| 39 | 1227–1230 | [#merge-readiness](#merge-readiness) | `093f434a35c5dc19` |
| 40 | 1264–1266 | [#merge-readiness](#merge-readiness) | `263356398c2de252` |
| 41 | 1276–1279 | [#merge-readiness](#merge-readiness) | `6a5c60d3a6d8bc0f` |
| 42 | 1305–1308 | [#codex-desktop-delegated-delivery](#codex-desktop-delegated-delivery) | `41f92aa3c9df5da8` |
| 43 | 1316–1322 | [#codex-desktop-delegated-delivery](#codex-desktop-delegated-delivery) | `58a4e693649b18f0` |
| 44 | 1530–1534 | [#universal-plugin](#universal-plugin) | `dc00c661f018d6bb` |
| 45 | 1545–1551 | [#filesystem-installer](#filesystem-installer) | `9ac803c1ca0497b0` |
| 46 | 1559–1561 | [#filesystem-installer](#filesystem-installer) | `6d94964f7cf9bb24` |
| 47 | 1565–1567 | [#filesystem-installer](#filesystem-installer) | `555501c803244059` |
| 48 | 1571–1573 | [#filesystem-installer](#filesystem-installer) | `a338c09d7a9d5ebf` |
| 49 | 1577–1579 | [#filesystem-installer](#filesystem-installer) | `1e3bf1b898f15a96` |
| 50 | 1584–1586 | [#filesystem-installer](#filesystem-installer) | `5e6f44ba08aa079d` |
| 51 | 1596–1598 | [#filesystem-installer](#filesystem-installer) | `f4d9a2adc6f57a94` |
| 52 | 1602–1606 | [#filesystem-installer](#filesystem-installer) | `f0d78f388ca39e1a` |
| 53 | 1612–1617 | [#filesystem-installer](#filesystem-installer) | `6d41cf02387eaf56` |
| 54 | 1623–1625 | [#filesystem-installer](#filesystem-installer) | `808ca1fbf51e2994` |
| 55 | 1629–1631 | [#filesystem-installer](#filesystem-installer) | `0cedbca8730cfc33` |
| 56 | 1666–1671 | [#verification](#verification) | `8789f493e20dbcb8` |
| 57 | 1683–1687 | [#verification](#verification) | `27b870c69af900e7` |
| 58 | 1704–1707 | [#verification](#verification) | `4887a98537661225` |

</details>
