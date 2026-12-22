# Living Roadmap

## 從 Loop Engineering 到 Graph Engineering

首輪依照[九階段路線與首輪實作計畫](plans/graph-engineering.md)推進 P0～P3。
接手前先核對[能力與比較基準](plans/graph-baseline.md)及各階段的驗收證據。
P0 補充 S1～S4 安全基準。P3 正式交付前依[操作與驗收清單](plans/graph-baseline.md)逐項核對資料保密、程式與文件、API 與 Agent、安裝與供應鏈。
[P4 證據圖](plans/evidence-graph.md)核對證據失效，[P5 任務協調](plans/task-coordination.md)比較可行選項，[P6 恢復](plans/task-recovery.md)核對失敗、交接與重算。這些離線建議不實際派工。首輪計畫保留原有九階段與當時範圍。P6.0 仍是契約核對。

### 六項架構原則

產品目標是讓使用者能選擇 Codex 或 Antigravity，在授權內自主完成工作，遇到缺證、失敗或中斷時能安全停止並恢復。兩端應各自獨立可用，協作由使用者選擇。單端與協作都須維持工程品質、可靠性與一致治理。Antigravity 支援是獨立的產品目標，即使 P8 六項選配全數不採用，仍須推進平台介面與驗收。未驗證的平台不得標為已支援。

降低貢獻門檻與成本是工程最佳化目標。新增能力無須先證明可以節省成本。若能說明新增的使用者價值、替代方案、合理負擔與回退方式，可在授權內接受較高的全生命週期成本。共用規則只在權威來源維護，平台轉接器（Adapter）是實現支援的工程方案。維護者應比較原生能力與轉接器，按使用者實際能完成的工作驗收。

**最小環境依賴**適用於以下六項原則。只具備已公布的核心必要依賴時，使用者應能安裝核心、執行基本操作及完成離線驗證，無須 Docker、Parallels Desktop、其他容器或虛擬機，也無須額外常駐服務。維護者的審查設施不得成為使用者的安裝前提。

維護者先評估平台原生權限、沙箱與受限執行介面，再評估作業系統內建隔離。額外設施須可選用、替換及移除，由 P8 逐項決定是否採用。各階段依[共同驗收條件](plans/evidence-improvement.md#六項原則的追蹤與驗收)記錄證據與缺口。

1. **平台獨立性**　單裝 Codex 或 Antigravity 即可走該端支援的流程，無須另一端的帳號、訂閱或憑證。核心保留獨立 CLI。
2. **模型獨立性**　核心不依賴 Astra、Neon、Persistent 或固定推理強度。平台介面處理選模、資格與派工，缺合格者須說明原因並阻擋相依操作。
3. **選擇性安裝**　核心、MCP、各平台 Adapter 按需組合。未選端不安裝、不讀設定、不要求登入。更新、回退與移除保留其他端及非受管資料。每個執行環境中，每項啟用的邏輯技能只允許一個有效來源，依[共存驗收](plans/platform-capabilities.md#技能來源與共存驗收)分端核對。
4. **離線可測試**　核心可用合成資料、模擬能力與版本化契約共用測試，不需網路、AI、金鑰或 MCP。線上整合另驗。
5. **協作可選性**　貢獻者可單端或不用 AI 開發與測試。Reason Network 和雙端協作均為選配。維護團隊補齊缺少的支援端驗證。
6. **治理一致性**　相同輸入、政策、能力與證據須產生相同判定及拒絕理由。保留必要獨立審查、S1～S4、適用的 Security Diff Scan 及完整最新提交合併審查。

**工具註冊與核心實作**分開驗收。同一執行環境中，每項啟用的邏輯工具只允許一個有效註冊，且須有明確路由。共用 CLI 集中實作可確定的工程判定，每條共用治理規則只有一個權威來源。Adapter 只處理必要的平台差異，保留適合模型判斷的工作。依[工具與核心驗收](plans/platform-capabilities.md#工具註冊與核心實作驗收)，新功能遵循，既有功能按需調整。不得為形式一致而全面重構、增加抽象層或執行依賴。

**適應模型與工具演進**也適用於六項原則。新模型推出或工具改版時，維護者依[版本變更驗收](plans/platform-capabilities.md#版本變更驗收)重驗提示詞、全域規範、技能、工作流程及既有補救機制。記錄升級適應成本，經驗證後可簡化、替換或退役已無必要的設計，保留安全、治理、品質和證據標準。

### P7～P11 的決策順序

持續運算決定何時繼續，Loop 規範權限與停止，Graph 核對依賴與證據。分開量測各層效益。以下分工須先核實能力、權限及可分享範圍。

| 階段與前置 | 任務與離開條件 |
|---|---|
| P7 前置決策 | 跨平台工程治理、任務編排與證據追蹤的首選名稱為 **Agent Delivery Steward**（`agent-delivery-steward`），備選 Dev Workflow Steward。新模組採中性命名，保留既有識別。此處僅記錄候選，不代表更名或平台支援公告。 |
| [P7 以證據改善流程](plans/evidence-improvement.md)，依 P2、P4、P6 | A 從失敗與成本提出 V3-A 提案，B 在 V3-B 隔離重播，C 盲評、拒絕退化並獨立決策，D 封存及回退。評估提示精簡、人工續行與圖建議。原生 Persistent 選配且預設零支出，完全排除 Responses API 24h Persistent。 |
| [P8 平台能力與選配評估](plans/platform-capabilities.md)，依 P7 各項證據 | 先界定 Antigravity 單端與跨端情境。依使用者價值、平台選擇自由、自主工作能力、可靠性、技術演進彈性及全生命週期成本，分別評估 MCP、記憶、資料庫、跨專案協調、事件喚醒及排程。逐項核對資料邊界與權限，分列使用者訂閱與使用成本、維護者負擔，以及技術演進、工程維護與能力擴展成本。獲准後才做雙端有界原型。不預建 MCP 或常駐服務。通過採納決策及名稱查核後才考慮公開新品牌。 |
| P9 平台介面與已採用選配，依 P8 確認的範圍 | 先固定共用契約，再按授權推進 Codex 與 Antigravity 介面。兩端均須能以 CLI 核對版本化 JSON、唯讀圖、可行與受阻原因、證據漂移、恢復預覽和帳本稽核。各端驗最小契約、隔離安裝、升級、回復與再升級。選配僅實作已採用項目。若採用薄 stdio MCP，再驗與 CLI 一致，不派工、寫入、自授權或自動重試，HTTP 另評。 |
| P10 雙端整合，依 P9 | 各端獨立驗收後再做跨端盲評。驗引導、能力、權限、模型路由、原生工具與派工界線。若採用 MCP，兩個 stdio 程序不得假設共享記憶。驗交接、唯一寫入者、在途結果及缺能力阻擋。依 P8 六個面向核對實際新增能力，與 P7 比較同一規則修改點、重複碼、測試工時及總維護成本。升級適應成本另與 P8 建立的基準比較。缺少可比資料時列未知，再依實證決定正式支援範圍。 |
| P11 選配第三平台，依 P10 與實際需求 | 在 Grok Build 驗同一 CLI 契約，若採用 MCP 再驗該介面，只補實測缺口，重跑既有端相容測試。需要改共用契約時另案，無需求即止。 |

固定 Core 提供 Markdown 契約，專案帳本保存事實，共用 CLI 實作判定。[Desktop adapter V2](runtime-adapter-v2.md) 只描述設計邊界。MCP 連通無法證明自動喚醒或強制執行。

Codex 統籌共用判定、Codex Adapter 及整合發行。Antigravity 端自 P7 參與能力盤點、介面設計及資格核對，後續負責該端原型與 Adapter。雙方每個工作包同時只有一位寫入者。長期優先評估獨立 clone，保留同機共用 clone 配獨立 worktree 的方案。

P7 將以雙向案例比較兩種模式。對已支援跨端的共用判定介面、安全或安裝契約重大變更，評估同版雙重獨立審查。提交前核對實際候選與必要掃描，推送前核對提交物件、完整範圍及目的地，PR 另做完整最新提交合併審查。詳見 [P7 的協作與證據驗收](plans/evidence-improvement.md#協作模式與放行證據)。此計畫不修改現行政策、權限或工具設定。

以下版本與個別議題記錄保留原有脈絡。

This roadmap is intentionally small and adaptive. `codex-dev-skills` evolves from real project maintenance needs: add or revise skills when repeated work proves that a workflow, policy, template, review primitive, or formal gate adapter should be reusable.

## v0.1.x: Public Foundation

- Keep the installer, catalog, skills, templates, and README aligned.
- Keep validation focused on public hygiene, runtime compatibility labels, and catalog consistency.

## v0.2.x: More Maintainer Workflows

- Desktop Runtime Wrapper V1 is retired. Its non-executable historical record
  does not provide a compatibility or execution path; current behavior belongs
  to native runtime contracts and active runtime callables.
- Loop engineering provides the explicitly selected or repository-required
  durable loop and ledger workflow. Ordinary bounded delivery starts with
  `project-delivery`; small changes may use `implementation-slice` directly.
  Independent implementation, documentation, review, continuation, milestone
  and Desktop-specific skills remain usable without entering a durable loop.
- Issue #77 / PR #78 delivered repo-owned loop state and ledger support as a
  durable baseline, not a future task-selection target. The repository-owned
  contract, templates, validator, tests, and v0.4.0 point-in-time release note
  record that completed milestone: keep source revision, task state,
  claim/lease state, verification evidence, review evidence, blockers, and next
  decisions in repository files first; treat future external memory adapters as
  optional cache or coordination layers unless a repository explicitly defines
  a stronger reviewed authority model.
- Loop Engineering V1 is tracked in issue #81. It adds one production route and
  transition core, structured YAML validation, revision/event/idempotency
  guards, deterministic workflow evals, native Goal mode, shared subagents, and
  thin scheduler/Desktop task adapters.
- Loop Engineering V2a shipped in v0.6.0 from issue #85. It adds deterministic
  capability classification, replaceable custom-agent profiles, runtime
  preflight/degradation, and route/worker/integration receipts while preserving
  the V1 authority model. The v0.6.1 compatibility patch from issue #89 aligns
  the deep-capability profile templates with the current Desktop-reported
  `gpt-5.6-sol` model ID while retaining exact-ID preflight and safe fallback.
- Loop Engineering V2a cost-aware routing shipped in v0.7.0 from issue #93. It
  adds a versioned class/tier route: Luna low for mechanical reads, Terra
  low/medium for exploration and routine work, Sol medium/high for advanced
  and deep/security work, and a narrow Sol xhigh exceptional tier. It preserves
  version 1 compatibility and V1/V2b authority.
- Issue #153 evolves that same V2a routing contract with event-driven
  coordination guidance and a Terra-high `senior` tier between routine
  Terra-medium and multi-trigger Sol-medium implementation. Terra-xhigh and
  Luna-max were eval-first candidates in that release. Current mappings are in
  [GPT-6 routing](gpt6-cost-routing.md). The `loop_v2a_` namespace remains a
  protocol identifier independent of the V3 improvement program.
- Milestone continuation adds a shared upper-layer workflow for checking bounded milestone task state across repeated invocations, selecting the next ready task, routing through existing delivery and continuation workflows, and keeping runtime scheduling outside the skill.

## Maintenance Approach

- Issue #242 / PR #392 added the bounded public App Server stdio fallback after native capability discovery. It supports explicitly authorized development handoff without restoring missing native tools. PRs #388 / #389 retain exact-head CI results across Ready transitions, PR #390 consolidates installer tests and adds Linux receipt-validator coverage, and Issue #393 / PR #394 adds bounded identity-mismatch diagnostics. These are completed source changes. Issue #251 and the historical controller mismatch cause remain unresolved; this record does not establish publication, installation or production-project acceptance.

- Issue #306 校正 Desktop local 預設、非同步 worktree 與 fork 中斷回合契約；
  共享層依使用者偏好及隔離需求選 checkout，CLI private-clone 邊界保持不變。
  修補版範圍見 [v0.31.1 候選紀錄](release-notes-v0.31.1.md)。

- Issue #282 的[memory-audit 預檢與隔離 canary](loops/issue-282/delivery-plan.md)
  沿用既有授權及報告，新增 advisory 缺件診斷與獨立 authority 環境接受。
  維持 default-off／空 production registry，不將 synthetic 驗收視為正式資格。

- Issue #269 的 runtime 相容性維護限於 Desktop sidebar 內建 headings、目前
  任務的 worktree reference 與 CLI dashboard 操作分類；維持獨立入口和共享
  完成契約。其 patch 發版評估見 [v0.24.7 候選紀錄](release-notes-v0.24.7.md)。
- Let real project usage reveal which skills need to be added or corrected.
- Prefer small, reusable workflow improvements over speculative workflow packs.
- Keep repo documentation aligned with installer groups, skill names, templates, and validation.
- Keep human gates explicit whenever a workflow approaches publication, release, merge, destructive action, or material risk.

## Backlog

- Issue #316 的[本機角色模型映射](guides/local-model-mapping.md)與純建議式 failover
  是保留的 default-off 有限基礎。依 2026-10-14 確認的後續方向，local／第三方
  角色模型接入停止新增投入；尚未完成的 CLI／Desktop 混合模型執行、planner
  接線、接手與資格化不是目前待交付目標。重新投入須另行決策與驗證。
  範圍與驗證缺口見[交付計畫](plans/issue-316-local-model-mapping.md)；
  [v0.34.0 候選紀錄](release-notes-v0.34.0.md)保留歷史內容，不代表目前發布計畫。
  決策整理由 [Issue #328](https://github.com/jeffery777/codex-dev-skills/issues/328)追蹤。

- [Issue #320](https://github.com/jeffery777/codex-dev-skills/issues/320) 接續 Hermes
  基礎交付，將工程階段與證據抽為[共用契約](../policies/engineering-workflow-contract.md)，
  Codex 與 Hermes 各用原生 adapter 完成規劃、實作、驗證、獨立審查／修正、
  文件同步、交付及接續。同案例驗收與 runtime 資格分開；不依賴 #316／LiteLLM，
  不啟用自動切模、常駐排程或記憶。範圍及同案發版評估見
  [工程計畫](plans/issue-320-portable-engineering-workflow.md)。

- [Issue #318](https://github.com/jeffery777/codex-dev-skills/issues/318) 新增
  Hermes Agent 基礎支援，獨立於 #316／LiteLLM。範圍為專用安裝、明確依賴、
  delivery／review gate／手動接續 adapters；沿用共用授權與 exact-head 契約。
  [需求矩陣](requirements/hermes-agent.md)、[設計](design/hermes-agent.md) 與
  [工程計畫](plans/issue-318-hermes-agent.md) 定義驗收。原生技能、真實訂閱
  模型、工具／隔離、委派品質與 session 各別驗證；缺口不得以合成測試補足。
  自動 model routing、session dispatch、Hermes Desktop／gateway／cron 與
  managed-memory adapters 尚未納入基礎支援。main 合併漂移後保留雙方項目，
  核對語意、版本及受影響驗證，不重排其他優先序；發版與名稱評估在同 Issue。

- Issue #292 將日常 profiles 遷移至 GPT-6 Sol／Luna，新增 everyday-only routine
  reviewer；deep/security/exceptional 保留 Astra，歷史 receipt 分版本驗證。
  [成本與路由說明](gpt6-cost-routing.md) 區分官方費率、runtime 可用性與有界
  CLI 驗收；技能按階段載入必要規則。這次明確範圍的採用決策不宣稱 Issue #223
  的 ME-01／ME-02／ME-03 已全部完成，實際安裝／設定仍是獨立操作。


- Issue #223 separates optional workflow references from Skill entry points,
  makes exceptional research routing preference explicit, and preserves
  historical receipt validation. Future model/default changes require the
  paired usage and quality trials in
  `docs/loops/issue-223/model-evaluation-follow-up.md`; static instruction
  reduction and synthetic routing tiers do not prove actual token savings.

- Issue #205 / PR #206 completed the v0.22.0 provider-neutral exact-head Merge
  Review baseline. Content readiness binds the final complete range,
  deterministic validation, findings, dispositions, and code/documentation
  coherence. Provider enforcement is reported separately. This repository
  retains its existing GitHub App/check/receipt/ruleset profile, while
  installed shared skills no longer impose it on GitLab CE or another forge.
  This completed baseline is not a future task-selection target.

- Issues #185, #190, #192, and #186 are completed exact-head rollout and
  immediate follow-up milestones, not future task-selection targets. Issue
  #185 delivered the trusted default-branch collector, dedicated GitHub App
  check identity, strict JSON receipt, and canary-first ruleset rollout; Issue
  #190 repaired the completed-check lifecycle; Issue #192 stabilized the Codex
  runtime compatibility baseline; and Issue #186 sharded repository tests
  behind the stable aggregate CI check. Together they form the durable
  post-v0.20 exact-head maintenance baseline while preserving separate human
  gates and the prohibition on executing untrusted PR code in the privileged
  collector.

- Issue #188 / PR #189 is reserved as intentionally retained operational
  canary evidence for that exact-head baseline. It is not pending product work
  and must stay unmerged. Canary cleanup remains a separate
  destructive human gate. Its live platform state, ruleset enforcement, and
  publication truth must be read from GitHub when needed rather than mirrored
  as mutable tracked current-state assertions.

- The release-state contract separates offline source/package version,
  candidate preparation, GitHub publication truth, active guidance, and
  historical notes. Active roadmap items do not carry a mutable current-release
  pointer; release-time publication checks read annotated tag and non-draft,
  non-prerelease GitHub Release metadata through the connector-first control
  plane. Ordinary repository validation remains offline.

- The v0.18.2 source snapshot recorded the precise `codex mcp-server`
  deprecation boundary without treating external MCP client support,
  connectors, or native Desktop tools as deprecated. It also added the
  fail-closed `--skip-unit-tests` validator mode and changed exact-head CI to
  run all non-unit checks and evals first, followed by one complete unittest
  discovery pass. Default validator behavior remained backward compatible and
  validation coverage was not reduced.

- Issue #175 / PR #176 published the v0.18.1 post-release state-coherence patch
  at merge commit `b5cb03ae467222215f42c3081cad796ad3a2ecf3`. The annotated
  `v0.18.1` tag and non-draft, non-prerelease GitHub Release bind that exact
  commit. The patch aligns active README, roadmap, readiness, continuation,
  version metadata, and drift-prevention contracts with the published v0.18.0
  state without changing shared, CLI, Desktop, or Memory runtime contracts,
  installer logic, target selection, installed payload behavior, or completion
  authority. Installer receipt metadata is 0.18.1. M2, V3-C, and Memory
  activation remain separately gated. The repository has no deployment target
  or publish/deploy workflow, so deployment is not applicable and the GitHub
  Release is not deployment evidence.

- Issue #171 / PR #172 delivered the Desktop Runtime Wrapper V1 retirement;
  Issue #174 / PR #173 published it as the v0.18.0 pre-1.0 minor release at
  merge commit `3b789e2f9749f2643b6fe75397d22f6e21a71ce2`. The retirement keeps
  wrapper-independent security invariants and native authorization, identity,
  fail-closed, private-state, external-write, and non-execution contracts; it
  does not create a replacement compatibility layer. The annotated `v0.18.0`
  tag and non-draft, non-prerelease GitHub Release bind the exact merge commit.
  The repository has no deployment target or publish/deploy workflow, so
  deployment is not applicable and the GitHub Release is not deployment
  evidence.

- Issue #167 / PR #168 published the v0.17.1 public-documentation coherence
  patch. It aligns
  README and the durable Operational Evidence continuation handoff with the
  released v0.14.0 M0/M1 baseline, removes stale routing to completed Issue
  #147 and v0.13.0, and adds regression coverage without activating M1 or
  changing shared, CLI, or Desktop runtime contracts. M2 and V3-C remain
  separately gated with release targets TBD.

- Issue #165 delivered the v0.17.0 context-continuity and fresh-rollover feature.
  Two unfinished review/fix rounds trigger a configurable assessment rather
  than automatic task replacement. The shared contract separates current-
  context regrounding, parallel bounded subagents, history-preserving fork, and
  checkpoint-only fresh rollover; binds single-writer stop/start ownership,
  lineage, idempotency, and anti-recursion; provides Desktop/CLI/IDE capability
  and fallback semantics; and keeps graph lineage advisory. CLI phase one is
  clean and non-interactive only. The bounded same-objective cost/quality pair
  is recorded in `docs/loops/issue-165/paired-run-evidence.md`; PR #166, the
  annotated tag, and the GitHub Release published that reviewed baseline.

- Issue #159 owns the v0.16.1 Linux qualification-timeout follow-up. Refresh
  entrypoints validate the existing bounded refresh timeout before contacting
  GitNexus and share one monotonic deadline across qualification, preflight,
  controller execution, and postconditions. Standalone qualification limits,
  fail-closed expiry, and all v0.16.0 identity/authority boundaries remain.
- Issue #161 owns the v0.16.2 Codex CLI/Desktop runtime-compatibility patch.
  It records CLI 0.149.0, keeps `codex agents` and UUID-only `codex queue` in
  the independent CLI control-plane adapter, adds privacy-gated immutable
  Desktop `share_thread` guidance, and preserves shared orchestration,
  completion authority, opt-in custom-agent profiles, and native runtime
  contract boundaries.
- Issue #157 completed GN-FU-01 in v0.16.0. It defines
  distinct primary-main, primary-branch, linked-worktree, detached, dirty, and
  PR base/head identities; binds exact evidence to complete relevant content,
  tool/configuration, and freshness; and makes old or missing sidecars
  explicitly advisory. Linked-worktree automatic refresh and remote-only merge
  advancement remain fail-closed. GitNexus remains non-authoritative.
- Issue #163 owns the v0.16.3 patch that prepared the historical V1 retirement
  evidence. Issue #171 later removed that obsolete surface after separate
  review, security evidence, recovery planning, and explicit authorization.
- Global profile synchronization follows the accepted Loop Engineering V1
  authority, goal, subagent, and human-gate contract. The separate global
  profile repository should not be edited in issue #81.
- Loop Engineering V2b is tracked in issue #91. It defines a versioned,
  backend-neutral external-memory safety contract, offline validator,
  deterministic dispositions, conformance harness, receipts, tests, and evals.
  It remains useful with no backend and preserves V1/V2a completion authority.
- Loop Engineering V2c-A shipped in v0.8.0 from issue #97. It establishes a
  default-disabled GitNexus 1.6.9 qualification boundary, strict schema-5
  identity/freshness metadata, an honestly narrowed handshake with `read_query`
  and all backend mutations unsupported, and an explicit offline `index-only`
  refresh controller. It remains unable to replace repository completion truth.
- Loop Engineering V2c-B shipped in v0.9.0 from issue #103. It adds bounded
  `SessionStart` plus `PostToolUse` Bash freshness checks and separately
  enabled auto-on-demand refresh only through the qualified V2c-A controller.
  Codex currently exposes no native `post-commit` event, so the Bash signal is
  explicitly incomplete and `SessionStart` compensates. Hooks remain optional,
  inactive-by-default guardrails; the adapter stays safe when hooks are absent,
  untrusted, malformed, or unavailable. V2c-B does not add eager reindexing,
  scheduling, a daemon, or a direct bare GitNexus mutation path.
- The v0.9.1 alignment patch was completed by issue #107 and PR #108. It
  updates the README to the shipped V2c-B baseline, records one real
  machine-local `notify-only` project-hook adoption without committing active
  configuration, and preserves the accepted next-program context for later
  tasks. The live report is advisory pilot evidence, not an
  operational-evidence schema or completion authority.
- The v0.9.1 repository-guardrail follow-up was completed by issue #109 and PR
  #110. It makes direct GitNexus analysis index-only by default and requires
  ready pull requests to close an open same-repository Issue through a
  template, fail-closed validator, and least-privilege CI check. These controls
  provide repository hygiene and traceability only; they do not change
  completion or merge authority.
- The bounded v0.9.1 release closure is tracked in issue #111. It aligns
  version and release metadata, closes Phase 0 program handoff evidence, and
  proves the post-bootstrap PR linkage workflow without implementing V2d-A.
- The v0.9.2 runtime-compatibility release closure is tracked in issue #117.
  It publishes the Codex CLI/Desktop interface refresh from issue #113 and the
  bounded CLI-only session handoff adapter from issue #115 without changing
  the V2c-B feature baseline or implementing V2d-A.
- The v0.9.3 Code Mode tool-orchestration maintenance release is tracked in
  issue #119. It adds one shared repository-owned batching and concurrency
  policy, deploys it through existing workflow-group dependencies, validates
  source and installed references, and preserves sequential fallback,
  approval, mutation-order, output-bound, and runtime-compatibility contracts.
  It does not change the V2c-B feature baseline or implement V2d-A.
- Loop Engineering V2d-A is delivered by issue #121 for v0.10.0. It defines
  `loop-operational-evidence/v0` core contracts for run receipts, iteration
  summaries, failure taxonomy, redacted environment fingerprints, and artifact
  references with strict offline validators, typed relationship rules,
  synthetic adversarial fixtures, and deterministic evals. The contract
  preserves false authorization, completion, external-write, and promotion
  invariants and stores no real operational records in this public repository.
- Loop Engineering V2d-B is delivered by issue #124 in v0.11.0.
  It adds separate strict improvement-lineage and projection families,
  baseline/candidate lineage, declared role separation, deterministic
  tool-neutral Markdown and typed graph manifests, and an optional declarative
  Obsidian profile while preserving V2d-A. See
  [the Operational Evidence program](programs/operational-evidence/README.md).
- The v0.11.1 compatibility patch release is tracked in issue #131. It
  publishes the Issue #129 / PR #130 Codex Desktop task-registration,
  project-placement, same-directory continuation, host-routing, and sidebar
  compatibility refresh; adds the bounded CLI manual interactive-fork
  guidance; and makes Python/PyYAML verification environment-aware without
  changing the V2d-B feature baseline or shared workflow semantics.
- Loop Engineering V3-A evidence-to-proposal is delivered by issue #133 and
  PR #134 in v0.12.0. It adds a separate strict proposal-set family,
  complete V2d-A/B lineage, deterministic integer scoring, stable ties and
  duplicate suppression, bounded hypotheses/output intents, synthetic
  adversarial evals, and a stdout-only manual/CI CLI. All outputs remain
  proposal-only behind a pending independent human/platform promotion gate.
  PlugMem, Mem0, external-memory integration, V3-B candidate execution, V3-C
  automation, approval, activation, merge, release, and deployment are not
  included.
- The v0.12.0 release closure is tracked in issue #137. It finalizes the V3-A
  release record, preserves Issue #135 / PR #136 as planning-only
  documentation, and binds the annotated tag and GitHub Release to the exact
  reviewed release merge commit without implementing V3-B or Agent Memory.
- The v0.12.1 compatibility patch is released through issue #139. It
  refreshes the current Desktop `create_thread` title, project-association,
  worktree-default, and list schema contract; adds one repository-owned Python
  resolver shared by Desktop worktrees, CLI worktrees/private clones, and CI;
  and preserves the independent runtime adapters and unchanged V3-A/shared
  workflow authority. Its annotated tag and GitHub Release are bound to the
  exact reviewed merge commit.
- The private manual/CI proof of concept satisfied the durable V3-A re-entry
  gate without placing private records or platform identity in this public
  repository. Issue #133 now implements the evidence-to-proposal slice only.
  Candidate output cannot self-approve, activate, merge, release, or deploy.
  V3-B execution and V3-C hooks, schedulers, controllers, database services,
  and graph execution remain deferred behind new gates.
- Issue #135 owns a separate docs-only V3-B re-entry and Agent Memory roadmap.
  It does not perform release closure, V3-B implementation, M0 qualification,
  backend implementation, or automation. The accepted dependency order is:
  after the separately published v0.12.0 baseline, implement and qualify V3-B
  isolated candidate evaluation; only then qualify a thin default-disabled
  local/manual/CI SQLite/FTS5 Memory M1 reference adapter through a separate
  Issue/spec/ADR/security review; and consider V3-C optional resident
  automation only after another human decision. M0 defines the
  contract-to-runtime, provider-neutral protocol, operation-authority,
  execution-receipt, lifecycle, concurrency, security/privacy, and
  memory-off/on qualification requirements without adding a backend. M2 may
  consider a second provider or MCP adapter only after M1 passes. V3-B and M1
  were later published through their separately authorized Issues; M2 and
  V3-C release targets remain TBD. PlugMem and Mem0 remain excluded.
- Issue #141 / PR #142 deliver the bounded V3-B isolated
  candidate-evaluation family as `loop-candidate-evaluation/v0`; Issue #143
  publishes that reviewed baseline in v0.13.0. V3-B uses closed synthetic
  manual/CI observations, one fixed policy, exact public environment matching,
  deterministic independent replay, memory-off by default, and an optional
  digest-only V2b-validated advisory-context seam. Its packet cannot promote,
  merge, release, deploy, activate, or perform an external write. Memory M1/M2
  and V3-C remain separate future human gates with release targets TBD.
- Issue #145 owns Memory M0 provider-neutral readiness. Its bounded candidate
  adds separate `loop-memory-operation/v0` and
  `loop-memory-qualification/v0` offline families, caller-owned exact
  operation authority, authorized-request composition, atomic receipt
  validation, logical-delete/idempotency/privacy/recovery boundaries, and a
  safety/conformance-only paired wrapper over unchanged V3-B outputs. It adds
  no SQLite/FTS5 import/probe/backend, schema/database, persistence, provider,
  MCP, PlugMem/Mem0, automatic recall/write, or V3-C. Memory-off remains zero
  backend/filesystem touch; physical purge and efficacy claims are deferred.
  M0 is included in the v0.14.0 public baseline but remains a non-backend
  authority and qualification layer.
- Issue #147 owns the separate Memory M1 SQLite/FTS5 reference-adapter
  candidate. It is additive, default-disabled, and local/manual/CI-only; uses
  an explicit approved machine-local state root; behavior-probes an isolated
  temporary FTS5 database; binds exact SQLite build, tokenizer, platform,
  schema, and capability fingerprints; accepts only bounded structured query;
  and carries M0 authority through atomic logical state plus receipt. It makes
  no efficacy, shared-host confidentiality, encryption, cross-host, physical
  purge, migration/repair, activation, or promotion claim. Issue #147 / PR
  #148 select **v0.14.0** for the reviewed M1 safety/conformance baseline.
- Issue #149 / PR #150 published the v0.14.1 compatibility and packaging patch.
  It refreshed
  current Desktop automation/thread/panel/terminal and Linux-preview contracts,
  keeps CLI `/plugins` and `/import` outside `cli-session-handoff`, packages
  the canonical repository skill tree as one universal plugin, makes the
  filesystem installer fail closed on imported/plugin duplicates, and
  separates Codex/ChatGPT memories and Computer History from Memory M1. It
  did not change the v0.14.0 M0/M1 feature baseline or activate M1.
- Issue #151 owns the v0.14.2 installer-backup isolation hotfix. It moves
  forced-update backups for filesystem skills, templates, and agent profiles
  into a deterministic managed state-root hierarchy outside Codex discovery
  roots; existing slots, unsafe boundaries, and cross-device rename conditions
  fail closed before mutation in the supported cooperating-installer model.
  Cooperating updates share a canonical managed-state namespace; distinct state
  roots targeting one custom path do not share its lock and rely on apply-time
  drift detection rather than process isolation. Legacy adjacent `*.bak`
  remains user-owned and receives dry-run-first guidance only. This does not implement GN-FU-01,
  change the M0/M1 feature baseline, or authorize merge, tag, Release, or
  deployment.
- Issue #153 / PR #154 published the v0.15.0 agent-orchestration and routing
  release. It
  reduces unchanged-state polling and worker progress chatter, prefers
  ownership-based packets over one-agent-per-discipline fan-out, and inserts a
  Terra-high `senior` tier before multi-trigger Sol-medium implementation.
  Terra-xhigh and Luna-max were eval-only in that release; existing `loop_v2a_` identities
  remain stable because that namespace names the routing protocol rather than
  the repository or V3 program version.
- Issue #155 owns the v0.15.1 runtime compatibility patch. It preserves the
  shared-layer/CLI-adapter/Desktop-adapter architecture while adding CLI
  `codex exec fork`, Desktop worktree-fork lifecycle semantics, a shared
  GitHub connector-first control-plane policy, and checkout-aware GitNexus hook
  guidance. Linked-worktree automatic refresh remains fail-closed; post-merge
  refresh applies only after the primary checkout advances locally.
- Issue #157 delivered the v0.16.0 GitNexus index-lifecycle release. Its
  `gitnexus-index-identity/v1` sidecar prevents clean-HEAD metadata from
  impersonating dirty, untracked, ignored-content, cross-worktree, or
  cross-branch state and adds clean PR base/head pair identities. It does not
  activate query adoption, shared indexes, scheduling, or completion authority.

## Memory M1 Local Pilot

Issue #209 owns the v0.23.0 default-off thin local opt-in pilot. It preserves
the M1 SQLite/FTS5 schema and M0/V2b authority chain, exposes only explicit
manual/CI use, and qualifies synthetic retrieval safety evidence. It does not
authorize activation, promotion, real-world efficacy claims, external
providers, automatic lifecycle behavior, or private/raw data storage.

## Proposed Memory Governance Milestone

[Issue #212](https://github.com/jeffery777/codex-dev-skills/issues/212) 追蹤本次
docs-only 研究與設計；實作須另開 Issue／分支，不以文件交付表示 MG1 功能完成。
此次版本評估建議不另發版：交付僅為研究與待核准提案，沒有改變安裝能力或
既有操作契約。若核准後的範圍改變而值得發版，版本範圍與發行準備仍沿用
#212，實際發布仍須另行核准。

下一個記憶治理里程碑 MG1 仍為規劃提案，參考 Mem0、Zep、Letta，
以及微軟相關 Memora／PlugMem 的公開設計；後兩者補充內容／檢索表示分離
與事實／方法型知識的整理，不授權自動採集、寫入或正式規則提升。
建議採唯讀 `memory-audit` 與具變更能力的 `memory-maintenance`，共用本機管理核心，
支援自然語言盤點、新增、修改、停止使用、內容刪除與容量管理。停止使用保留內容；
內容刪除涵蓋舊版與衍生資料；磁碟空間回收另行量測。舊或少用不構成自動刪除授權。
完整里程碑須包含內容清除與容量驗證，不能把只完成停止使用當作全部交付。
既有 M1 仍只支援 logical delete；新 storage/operation contract 須另行核准與資格驗證，
本次不實作、不啟用外部 backend，也不更改既有版本／發行紀錄。詳見
[里程碑規格](memory-governance-milestone.md)與[外部設計研究](memory-governance-research.md)。

#212 的文件已由 PR #214 合併；#213 追蹤 G0 契約接受，#225 提供
[獨立合成格式與離線 checker](memory-governance-g0-contract.md)，包括精確 scope／
revision／preview-confirmation 綁定、有限 profile、分段清除聲明及防重播案例。
合成測試值不是產品預設。G0 合成證據不能證明真實交易、內容清除、
容量回收或人類接受，也不提供 G1／G2 執行核心；產品接受見下述 #213 紀錄。
#222 的歷史 annotation 追溯另見
[來源分析](loops/issue-222/source-analysis.md)；不與 class-crowding 混為同一缺陷。

#225 的 G0 已由 PR #226 合併；#213 延續
[G0 接受資料](loops/issue-213/g0-acceptance.md)及
[原生記憶共存邊界](native-memory-coexistence.md)。原生召回、本專案 backend 與
交付證據分開，效益比較須控制原生記憶與 context management 狀態。
PR #226 的 G0 合成材料是部分交付；#213 另補生產儲存／授權與 profile 決定，
與合成測試分別取得接受。原生共存補充不新增記憶 runtime，也不變更 v0 schema。

#228 的 [流程審計](loops/issue-228/delivery-audit.md)補入 revision-bound 來源、
驗證狀態與方法型知識前提的 G0 接受要求；#213 的生產契約將其具體化。

#213 的[生產契約](loops/issue-213/g0-production-proposal.md)已具體列出
fact／procedure 來源格式、十二項 profile、容量估算、可信 host/readback、普通索引與
SQLite 故障邊界。依使用者後續提出的容量方向，預設硬上限調為 4 GiB，
保留建立時可設定、80% 提醒與動態維護空間。2026-09-07 使用者明確接受其餘產品／
資料條件並要求完成 G0；本包正式審查、CI 與合併完成後，可另立 G1 執行 Issue。
合成計算與故障 oracle 不代表 runtime qualification。這是 repository 設計工具，
不新增 installed 記憶能力；真實 host／來源／儲存與故障資格仍由 G1／G2 驗證。

## 技能執行相容性與記憶工作的順序

[Issue #232](https://github.com/jeffery777/codex-dev-skills/issues/232)處理一般技能
的契約相容執行方式選用；先完成其驗證、審查及獲准部署，再接續
[#231](https://github.com/jeffery777/codex-dev-skills/issues/231)的記憶範圍路由、
跨儲存刪除與專案退場設計，之後依已接受契約推進 G1 → G2 → G3。
這是降低入口返工的工程排序，不新增 G0 的資料依賴，也不宣稱記憶 runtime
已完成。#231 須在 G1／G2 自然語言入口定案前完成。
原生能力選用保留[原生記憶共存邊界](native-memory-coexistence.md)，不能自動
替換 M1／MG1 backend、雙寫或啟用。版本判定與必要發行準備沿用 #232。

#231 的[範圍與生命週期設計](memory-scope-lifecycle-design.md)與獨立 metadata oracle
提供路由、有界查詢聲明、精確 preview/confirmation、漂移／重播防護、逐目標結果
及明確退場案例。這是 repository 合成驗證，尚未提供自然語言或儲存執行入口。
全域 managed backend/quota、多儲存生產上限及退場事件契約另待接受；
G0 單 root 與批次排除保持不變，#213 可獨立結案。
後續 Issue-first 工作包依 G1 → G2 → G3 實作可信 host、儲存及故障資格；
不得將 #231 驗證視為真實清除、跨儲存原子交易、發布或安裝證明。

#235 的 G1 第一切片涵蓋單專案 schema、可信 ports／空 production registry、
版本／current-only projection／proof 交易與隔離 synthetic tests；詳見
[交付範圍](loops/issue-235/delivery-plan.md)及[驗證證據](loops/issue-235/verification-and-review.md)。
這是部分核心，沒有真實 adapter、自然語言入口或 G2 清除資格，不能宣稱完整 MG1。
M1 public API 保持不變，#222 與 #188 不併入。最終發版判斷仍在同一 Issue。

#245 的 G1 第二切片補本機 clock、單 root registry、repo-artifact bytes 綁定及
明確 port 組合；以新建 synthetic Git／SQLite 驗證完整操作與拒絕邊界。
[範圍](loops/issue-245/delivery-plan.md)及[觀察證據](loops/issue-245/verification-and-review.md)
保留實際 ENOSPC／CANTOPEN 與未完成恢復、temp／最壞 latency 資格的區別。
未提供 production source／confirmation／qualification，不啟用真實記憶或 G2。

#247 補上 [G1 程序重啟讀回契約](loops/issue-247/process-loss-contract.md)：
proof-v2 在原 2 KiB 上限內保存固定比較摘要，新 reader process 重新驗證權限、
來源、root、外部副本與容量；不保留完整 preview、不恢復 mutation handle。
僅限新建 synthetic roots，舊 schema 拒絕且不 migration；
[驗證與審查狀態](loops/issue-247/verification-and-review.md)不代表 production 資格。

#253 的[儲存故障切片](loops/issue-253/verification-and-review.md)補上明確分開的
quota FULL／CANTOPEN／reply-loss 對照、fresh readback 一致性與完整持鎖區間量測。
APFS 新映像在建立階段失敗，本輪物理 ENOSPC／SQLite FULL 恢復仍 incomplete；
named/own-fd 取樣不證明完整 temp 或 J/T/G 上界，沒有 production code／registry 變更。

#274／PR #275 及 #276／PR #277 已加入唯讀報告與 audit-only adapter。
#278／PR #279 完成[單次要求整合](loops/issue-278/delivery-plan.md)，以隔離資料驗證
可信 factory／dispatch、CLI 報告及異常後恢復；production registry 仍空。
驗收重點為異常處置，允許受控注入經實際路徑，不要求物理耗盡或真實專案。

#280／PR #281 完成[持久授權 provider](loops/issue-280/delivery-plan.md)：獨立 lifecycle
紀錄、原子單次消耗及原 owner 撤銷；磁碟不恢復 grant，結果不明停用 provider。
隔離驗收包含 commit 前後失敗、程序中斷、重播及最後揭露撤銷；
盤點資料仍唯讀，authority bookkeeping 另有寫入，正式啟用保持獨立接受。

#282／PR #283 加入 [metadata 預檢與隔離 canary](../skills/loop-engineering/references/memory-audit-preflight.md)，
#288 新增[固定 synthetic stop/resume 操作入口](../skills/loop-engineering/references/memory-maintenance-pilot.md)，
每步獨立確認、等待後重驗與讀回；stop 保留版本，resume 不新增 revision。
異常以拒絕或 unknown 處置，不要求物理耗盡；production registry 仍空，完整 G1 尚未 qualified。

#297 延伸同一 synthetic 入口的 add/update 情境：從空 root 開始，每次分別確認，
update 顯示與 preview 前態一致的完整舊／新內容及各自來源。一般 recall 只命中
current revision；舊版保留，stop/resume 不增加版本。每步以 fresh readback、audit
及新舊關鍵詞核對，故障後不重試；[驗收紀錄](loops/issue-297/verification.md)
分開記載合成情境與正式資格，並未啟用真實記憶或 G2。

#299 延伸同一入口的固定 add/update/restore 情境。還原預覽從相同 snapshot
讀取 current 與指定保留版本全文；獨立確認、重新驗證原來源後建立新 revision，
保留歷史、只召回 current。[工作計畫](loops/issue-299/plan.md)及
[驗收紀錄](loops/issue-299/verification.md)保留 synthetic 與正式資格的區別；
production registry 仍空，沒有任意 root/import、G2 或原生記憶啟用。

#304／PR #305 新增可安裝的 [memory-maintenance 薄入口](../skills/memory-maintenance/SKILL.md)
及 [可信 host 整合契約](../skills/loop-engineering/references/memory-maintenance-entry.md)。
單一本機 POSIX root、固定 Git artifacts 與 process-local authority 支援五操作；
每步獨立 preview／confirmation、執行前重驗、單次消耗與 fresh readback。
隔離驗收涵蓋來源／狀態漂移、撤銷／過期、重播、程序重啟及交易／讀回故障；
此結果不證明 production ports 或完整 G1／MG1 資格。一般 CLI／Desktop 在缺少
正式 host ports 時回報 unavailable；production registry 仍空，維持 default-off。
詳見[本包計畫與驗收範圍](plans/issue-304-memory-maintenance.md)。

#310 整合 [固定 operator CLI](../skills/loop-engineering/references/memory-maintenance-local.md)，
採同 UID 可信邊界、官方 source 隔離 runtime、逐次 operator source／環境／完整 preview
接受（human 或受明確委派的 agent）及 root 首用／enable／disable。受限 `mg1-local-operation/v1` 容量不足安全拒絕，
SQLITE_FULL 等錯誤以獨立讀回分類，不要求實體滿庫實驗，不保證滿庫 stop；完整
G1/MG1 與 native Desktop confirmation 尚未資格。實作／actor 驗收狀態見
[計畫](plans/issue-310-memory-maintenance-local-entry.md)。

#284／PR #285 加入[固定 synthetic 操作 pilot](../skills/loop-engineering/references/memory-audit-pilot.md)。
兩次確認、等待後重驗、異常停止與 owner close 已有隔離驗收；production registry
仍空，既有專案／原生記憶未啟用。後續工作不得把操作示範當成 G1/MG1 qualification。

#265 的[儲存可靠性切片](loops/issue-265/verification-and-review.md)補 reader/control
temp／sidecar、有效 pragma、容量與完整鎖區間，並在 filler 恢復失敗時停止依賴讀回。
仍為 synthetic-only；物理試驗、完整 J/T/G 與 production 資格分開記錄，不啟用 backend。

#271 在第四次觀察後，經使用者明確同意改以
[儲存失敗處理驗收](loops/issue-271/failure-handling-acceptance.md)為現行 DoD：
真實 page-quota FULL、正確結果判定、防重播、失敗停止及重新確認後的正常操作。
使用者進一步澄清實體耗盡研究不列入需求或後續待辦；[範圍決定紀錄](https://github.com/jeffery777/codex-dev-skills/issues/273)
以 not_planned 結束。原 MR-272-01／FOURTH-EVIDENCE-01 作為本包 blocker 的要求為
Rejected（不適用現行需求），也未宣稱實體限制已修復。正式 review 仍須
核對新範圍、證據及 provider gates；完整 G1/MG1 qualification 維持未完成。

以下保留範圍調整前的點時紀錄。#271 的[第一次容量恢復觀察](loops/issue-271/verification-and-review.md)與
[追加交易前觀察](loops/issue-271/pretransaction-verification-and-review.md)各自完成
新 APFS image 的 OS ENOSPC、own filler 空間釋放與 fresh readback；第二次填充時
journal 不存在，但 SQLite 仍成功提交，兩次均無 physical FULL。該兩次額度已耗用，
其後完成同步準備及另行授權的第三次試驗，結果如下。當時 Issue 部分完成、PR 維持 draft。
不自動重試或擴容，不以局部實證宣稱 G1/MG1 qualified，也不另發版。

後續[填充同步準備](loops/issue-271/filler-sync-preparation.md)補同步與容量觀測、
worker deadline／partial-output 回歸；其後的[第三次觀察](loops/issue-271/sync-verification-and-review.md)
確認同步成功，但 SQLite 仍 applied，physical FULL／失敗後 control 驗收仍未完成。
容量恢復、fresh readback 與正常 detach 已核對；當時三次額度均已用完，未啟動第四次。
先重評 filler 與目標交易配置差異，不推定 APFS 根因或原樣重跑；新實測方案或
驗收範圍調整須另行決定，不能以同步成功取代 physical FULL。

方法研究後，使用者同意[同步後探測與小檔補壓準備](loops/issue-271/pressure-pool-preparation.md)：
固定三個 own filler，共用原容量／時間上限，增加 EOF／短寫及分階段觀測，
確認全部 filler 恢復後才允許讀回。該階段只有離線候選方法準備，未啟動第四次實測；
其後另行授權的結果如下，事前設計不能替代物理恢復證據。

[第四次補壓觀察](loops/issue-271/pressure-pool-verification-and-review.md)在新增單次授權後
執行：同 fd 同步後無法延伸，但另一個小檔仍可寫入 896 KiB；SQLite 回報
CANTOPEN／not-applied，沒有 physical FULL。第 0、1 filler 的恢復流程也回報
ENOSPC，全組恢復 unproven，故 fresh readback／control 未執行；已正常卸載，
保留映像及證據。累計四次額度已使用，不預排第五次；先研究可恢復的壓力控制
與錯誤位置，再決定新方案或驗收範圍。當時 Issue open／PR draft、原 DoD 未完成；
四次觀察至今仍不證明實體恢復或 qualification，後續範圍決定見上方現行契約。

2026-09-09 使用者調整工程順序：[Issue #237](https://github.com/jeffery777/codex-dev-skills/issues/237)
先校正共用派工、續行與交接提示詞，完成驗證、審查及適用發版，再續推 G1
剩餘資格／G2／G3。#235 已合併的第一切片保留；此排序不回退已完成工作，
也不啟用真實記憶。模型／effort 維持既有分層，當次內容依
[提示詞組合指南](main-agent-and-subagent-settings.md#依當次工作組合提示詞)填寫。
本優先工作包的 release 準備與結果依 #237 證據判斷，不另建立發版 Issue。

## Non-Goals

- General prompt collection.
- Private workflow migration guide beyond the public compatibility notes.
- Runtime-local state capture.
- Credentials, private paths, local logs, app state, or machine-specific config.
