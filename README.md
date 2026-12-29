# codex-dev-skills

本來源採正式 Core v0.5.0 的完整 31 檔，並接入共用寫作契約：一般工程摘要保留簡短最低要求，實質文件撰寫、修改、翻譯與審查才按需讀完整規範。文件技能保留文類、作者聲音、技術精度及必要術語，區分忠實引用與自行研究證據。來源／封裝版本以 `catalog.yaml` 為準；固定身分與候選範圍見 [loading contract](policies/core-contract-loading.md) 及[準備紀錄](docs/releases/v0.51.0-split.md)。這些資料不證明已發行、已安裝或 Session 已載入。

This source adopts the full 31-file Core v0.5.0 snapshot and its on-demand writing contract. Routine engineering summaries keep minimum requirements; substantive document tasks read the full text. Preserve genre, author voice, precision, necessary terms and machine literals, with supported citations distinct from own research evidence. The catalog defines the source/package version. Publication, installation, session loading and runtime qualification remain separate.

歷史 v0.36.0 來源固定 Core v0.2.0；當時二十檔清冊及 installer 來源見 [loading contract](policies/core-contract-loading.md) 與 [0.36.0 準備紀錄](docs/releases/v0.36.0-split.md)。下方舊 pin 的版本描述保留為其歷史範圍。Publication 仍核對對應 annotated tag／Release，不由來源版本或測試結果推定。

The historical v0.36.0 source pins Core v0.2.0 with twenty files and explicit prior installer history. The linked loading contract defines that fixed identity; older pin descriptions retain historical scope. Source/package preparation does not prove consumer publication, installation or full runtime qualification.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Runtime: Codex CLI + Desktop](https://img.shields.io/badge/runtime-Codex%20CLI%20%2B%20Desktop-blue)](#runtime-compatibility)
[![Repo hygiene](https://img.shields.io/badge/hygiene-validate--repo.sh-informational)](#verification)

給 Codex CLI／Desktop 使用的開源工程工作流：把明確的任務帶過規劃、實作、驗證、
獨立審查、文件同步與交接。技能提供可重用步驟與證據要求；當次 runtime 提供工具，
使用者與專案決定授權。安裝成功、子代理摘要或測試綠燈都不等於可以發布或合併。

繁體中文預設顯示；[English](#english) 跳到下方後點選展開。英文以清楚、一致為目標，
完整 ASD-STE100 符合性尚未驗證。

文中四個常用詞：

| 詞彙 | 意思 |
| --- | --- |
| runtime | 當次執行環境，包括可用工具、版本與權限 |
| profile | 可選的角色／model／effort 設定檔；檔案存在不證明當次可用 |
| DoD（完成條件） | 開工前約定、可查核的完成標準 |
| formal gate（正式關卡） | 根據證據判斷能否進入下一階段；不增加操作授權 |

<a id="who-it-is-for"></a>
Codex 交付與審查以既有報告連結需求來源、保留條件與驗證，並列出條件式 Lesson candidates（無則 none）。候選先查既有規則，只作建議，不自動保存或改規則；完整 `dev-retro` 仍須當前使用者明確選取。

macOS 的 Codex CLI 受管交付須先依[執行前來源核對流程](docs/plans/platform-cli.md#codex-cli-受控交付判定)確認技能、共用 CLI 與治理範本。來源不明時停止相依操作。

## 適合誰、何時使用

適合維護開源或團隊 repository、需要明確驗收與人工決策邊界的使用者。
用日常語言描述目標即可，不必先知道技能名稱。執行任務的 Agent（包含主／協調
Agent）依使用者意圖、專案規範與當次可用技能，選最小適用工作流；明確手動指定
技能或方法仍有效。下表供理解選擇與手動使用，一般有界交付不需要先建立 loop ledger。

<a id="usage-examples"></a>
<a id="choosing-an-entry-point"></a>
<a id="focused-implementation"></a>
<a id="routine-code-review"></a>
<a id="routine-documentation-review"></a>
<a id="orchestrated-review-closure"></a>
<a id="bounded-milestone-slice"></a>
<a id="task-continuation"></a>
<a id="merge-readiness"></a>

| 你的目標 | 最小適用入口 |
| --- | --- |
| 改一個已界定的小問題 | `implementation-slice`；不清楚下一步時先用 `planning` |
| 只讀審查程式或文件 | `code-review`／`docs-review`；高風險程式差異用 `code-review-deep` |
| 推進一個較大的有界目標 | `project-delivery`／`project-orchestrator` |
| 從已保存狀態接續 | `task-continuation`／`milestone-continuation` |
| 明確選用 durable loop、接續已識別的當前 loop，或專案要求本目標使用 loop | `loop-engineering`；無關歷史檔案不觸發 |
| 手動回顧已界定任務的經驗 | 明確指定 `dev-retro`；先查既有規則，只提出建議 |
| 評估 change request 的完整差異 | `merge-review`／`merge-review-deep`；正式決策另用適用 gate |

`dev-retro` 僅在當前使用者明確選取時啟動，不因任務成功、失敗或 review 自動執行。
它依證據先查既有規則，再建議專案、Codex 技能包、共享 Core 或個人指示的歸屬；
個人建議僅供使用者檢閱。成功經驗可直接整理，不偽造 V3-A failure／lineage。
不自動改規則、開 Issue、發布，亦不啟用 loop、memory 或 hooks。

Agent 須先完整讀取所選來源的技能本體與已觸發依賴，再做相依工作；名稱、描述與
檔案存在都不等於已讀取。這是技能契約，實際載入與行為須按當次入口查核。
[完整技能選擇指南](docs/skill-selection-guide.md) 說明來源辨識、缺件處理，以及
primitive 與 formal gate 的差別。
[進階 reference](docs/guides/workflow-reference.md#prompt-examples) 保留原 prompt 範例；
單純要求 review 時保持唯讀，除非使用者另外要求修正。

<a id="quick-start"></a>
## 快速開始

從已核對的 source checkout 先查看可選群組：

```bash
./install.sh list
```

再於[安裝選擇](#installation)選 **plugin 或 filesystem 其中一條路徑**。
安裝後開新 chat/session，直接描述工作，例如：

```text
修正這個可重現的小 bug，驗證後回報差異。
Review the current diff for bugs and missing tests. Stay read-only.
先釐清這項改進缺少的需求，再提出有界計畫。
Continue the saved task in docs/current-task.md and stop at its delivery boundary.
```

需要手動選取時仍可指定，例如 `Use code-review on the current working tree.`。
明確選取不增加修改、委派或外部寫入的授權。

開始工作前讀目標專案的 `AGENTS.md`、規格、計畫及 Git 狀態，明定 scope、DoD、
writer 與驗證方法。已給定的明確授權持續有效；遇到新範圍、破壞性操作、風險決策
或未授權外寫才停下。Review／gate 本身不增加任何操作權限。

<a id="installation"></a>
## 安裝選擇

同一 Codex profile 只使用一種 distribution、一個技能 target，避免重複 selectors。
安裝不會改個人主代理設定或授權 live runtime 操作。

### Universal plugin

Repository marketplace 指向 `plugin/codex-dev-skills/` 的窄套件；不把整個 checkout
或未追蹤狀態放入 plugin cache。CLI 在 source checkout 執行：

```bash
codex plugin marketplace add .
codex plugin add codex-dev-skills@codex-dev-skills-local
codex plugin list --json
```

Desktop 使用 repository marketplace source。安裝後開新 chat/session；同一 profile
不要再疊加 filesystem 安裝。`/plugins` 是 CLI 互動瀏覽器，不是交付授權。

### Filesystem installer

安裝、更新或移除受管技能前，請確認同一個 Codex profile 可執行
`codex plugin list --json`。可用 `CODEX_CLI` 指定可信 CLI 的絕對路徑。
可以與來源及版本快取均可核對、技能不衝突的本機外掛共存。僅使用 Desktop 且無相容
CLI 時會受阻。檢查只涵蓋指定探索範圍。發現同名或來源不明時請保留原件與收據，
依[來源核對說明](docs/installer-source-integrity.md#技能來源核對)釐清後再試。

日常開發若在同一個 CLI 或 Desktop 任務內完成實作、審查與交付，
**首次使用檔案安裝時，建議選 `--native`**。需要分工時，優先使用當次可用的原生子代理。

```bash
./install.sh install --native
```

`--native` 一次選取 `codex-review-workflow`、`codex-delivery-workflow` 及相依的
`shared-review-gates`。單裝交付群組只有審查關卡，缺少審查技能。
這個選項不會啟用原生工具，也不會提供獨立唯讀隔離或授予審查資格。

| 需要的功能 | 選擇 |
| --- | --- |
| 長期專案需要跨話題交辦或更換協調者 | `./install.sh install --orchestrated` |
| 只做審查 | `./install.sh install codex-review-workflow` |
| 只加交付流程 | `./install.sh install codex-delivery-workflow` |
| 獨立 CLI 工作階段、隔離執行或 App Server 備援 | 另選 `codex-cli-session-handoff` |
| Desktop 獨立話題、工作樹或側邊欄控制 | 另選 `desktop-delivery-workflow`，會帶入 CLI 備援及舊別名 |
| 固定子角色與推理深度 | 明確選裝 `codex-agent-profiles`，不含於 `--native` 或 `--all` |

`--orchestrated` 選取審查與 Desktop 群組及其相依項目，包含 CLI 交接與舊別名。
目前和 `--all` 同為五個標準群組、28 個技能。前者依指定群組及相依關係選取，
後者涵蓋所有一般群組。兩者都不會新裝角色設定。選用長期專案方案時，
用 `./install.sh diff --orchestrated` 比對，再用 `./install.sh update --orchestrated` 更新。
若跨版且已管理角色設定，須先核對完整範圍後用 `--all`。
兩個工作流程選項均不可混用，也不適用於移除。

已有安裝時，先用 `./install.sh status` 核對目標。若只更新共用流程，用 `./install.sh diff --native`
比對這三個群組。確認範圍後才執行 `./install.sh update --native`。
同版更新會保留其他群組，從 `--all` 改用 `--native` 不會移除已裝的技能。
跨版更新須涵蓋所有受管群組，若有其他群組，先確認 `--all` 的範圍。
不可混用選擇器，也不支援 `uninstall --native`。
[選擇依據與模型對照](docs/plans/issue-413-native-delegation.md)。

安裝 profiles 會寫入 runtime TOMLs，須先 preflight、再讀回身分；不會啟用 candidate routing，
也不會選取或改變目前 chat 的主代理設定。
`./install.sh install --all`／`./install.sh update --all` 也涵蓋 Desktop 群組，應先確認需要。

預設 skills 在 `~/.agents/skills`，templates 在 `~/.codex/templates`；
`CODEX_DEV_SKILLS_TARGET=legacy` 保留 `~/.codex/skills` 相容入口，不會搬移或刪除舊安裝。
自訂 `CODEX_SKILLS_DIR`／`CODEX_TEMPLATES_DIR` 必須明確設定
`CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS=YES`。

先檢查 `status`／`diff` 再 update；uninstall 是刪除操作，須明確確認。
新安裝／受管替換使用 `0700` directories、`0600` regular files、
`0700` source-executable files，可能影響其他本機帳號的讀取權。Unsafe paths／碰撞會拒絕，
不會偷偷修權限、搬移 imported/plugin state 或覆寫 `~/.codex/AGENTS.md`。
交易 rollback 有明確限制，並非所有失敗都原子回復；出現 `CRITICAL` 時保留
回報位置，先人工核對。詳細命令與前置見[進階安裝 reference](docs/guides/workflow-reference.md#installation-reference)
及[排錯指南](docs/troubleshooting.md)。

固定來源更新與降版由目前受審 installer 讀取明選的 `--source` payload；不執行舊
installer。新 receipt 綁定完整 targets 與每檔內容；舊 `installed.jsonl` 不證明管理權，
需 Agent 先盤點實際舊安裝並協助換版，不用 `--force` 或刪 receipt 略過。跨版本須選
全部管理群組；成功後只清理本次可重建 originals，歷史 backups／未知資料與回復失敗
原件保留。完整前提與失敗限制見[固定來源安裝與回復](docs/installer-source-integrity.md)。

<a id="runtime-compatibility"></a>
<a id="cli-and-desktop-entry-paths"></a>
<a id="codex-cli-session-handoff"></a>
<a id="codex-desktop-delegated-delivery"></a>
## 原生委派與獨立任務

需要你決策或每項任務結束時，協調者會[向你回報](docs/context-continuity.md#協調者何時向你回報)。
有待決事項會列出選項、推薦方案及理由。整體尚未完成時會建議下一步及原因，
全部驗收通過後則明確回報任務已完成。

長期專案在每項工作開始前與驗收後，由 Orchestrator 依下一項已授權任務的規模、
可否獨立處理及目前上下文狀況[評估接續方式](docs/context-continuity.md)。
獨立工作者回報原協調者。若要換人接手，原協調者先停止寫入，新話題核對交接紀錄、
分支與提交後才能接手。Desktop 建立話題需要使用者明確要求，跨話題傳訊也須明確許可。
安裝不授權派送。沒有下一項工作就結束，沒有可靠的交接效益資料則先在原話題重新核對。

| 要查的內容 | 入口 |
|---|---|
| 階段與架構原則 | [Roadmap](docs/roadmap.md) · [P7 詳細計畫](docs/plans/evidence-improvement.md) |
| 接手與協作 | [交接查核](docs/handoff.md) · [代理分工](docs/agent-collaboration.md) |
| 更名與開發流程 | [遷移規劃](docs/plans/evidence-improvement.md#候選名稱遷移及交接) · [貢獻指引](CONTRIBUTING.md) |

**優先沿用當次已提供、語意相符的原生能力。** Subagents 與獨立 thread/session 是
兩種生命週期；不要為已原生的建立、派工、等待與結果回傳再加一層控制器。
`desktop-thread-delegation` 只處理共享編排已選定的任務去向，不負責選下一項工作。

| 需求 | 怎麼選、驗什麼 |
| --- | --- |
| 目前工作內的有界子任務 | 使用當次 native subagent 的 spawn／steer／wait／collect／interrupt；記錄 parent／child、scope 與 ownership，主代理整合實際產物 |
| 真正獨立的 task/thread/session | 明確有此需求與授權後，選當次 CLI/TUI 或 Desktop 的公開控制面，核對完整 namespace／schema、來源 cwd／host、ID、啟動與續行語意 |
| 缺能力或契約不相容 | 保留 `unknown`／`unavailable` 的實際搜尋範圍，使用手動 prompt 或相同契約的安全 fallback；不借用另一入口的 payload |

安裝 skill 不會注入 runtime 工具。初始清單沒有工具時，若有正式 deferred discovery
就先查核；無法完整觀察不能直接宣稱平台不支援。CLI `/app` 或 `codex app <path>`
只轉換操作入口，不改任務授權與完成標準；Desktop fork 可能包含 interrupted active turn，
應讀回 ownership 與狀態。以公開讀回確認 unknown dispatch
結果，再決定下一步，不盲目重播。

原生工具缺席且已明確授權時，可另外選用[公開 App Server stdio 路徑](skills/cli-session-handoff/references/app-server.md)，在執行主機建立、續行或分叉有界任務。可寫工作需要 workspace 授權與獨占 writer；子任務不取得網路、Apps／plugins／MCP 或發布權限，也不自動載入 plugin skills。這條路徑不恢復缺少的原生工具、不接管既有 writer，也不等同舊 exec 的 private-clone 隔離。

現有 CLI shell executor 的 private clone、expected HEAD、bounded patch、exact UUID、
replay／no-recursion 與 source readback 保障仍有效；沒有證據證明其他 native 路徑
與它等價。既有 executor 與原生優先的選路保持，不宣稱所有 fallback 冗餘已移除。

CLI、CLI TUI、Desktop、Bundled CLI 各自驗證版本、工具、有效 model／effort、權限、
來源與產物；一個入口成功不替其他入口取得資格。原生 subagents 可共享 parent sandbox；
唯讀角色指示不等於獨立 OS 隔離。命名 model／role mappings 依
[model policy](policies/model-selection-policy.md)／[主與子代理設定](docs/main-agent-and-subagent-settings.md)，
不把舊點時 compatibility 紀錄當作當次資格。

`shared` 是共享工程步驟，`cli` 是 CLI 入口，`desktop` 需要獨立 Desktop 控制，
`plugin-dependent` 需要指定 plugin／connector。`desktop` 相容標籤不把共用推理或
subagent delegation 限定為 Desktop。完整界線見
[native capability contract](docs/native-runtime-capabilities.md#thread-capability-discovery)、
[shared subagents](docs/native-runtime-capabilities.md#shared-subagents)、
[CLI adapter](skills/cli-session-handoff/SKILL.md) 與
[Desktop adapter](skills/desktop-thread-delegation/SKILL.md)。

<a id="safety-and-privacy"></a>
<a id="included-scope"></a>
<a id="excluded-scope"></a>
<a id="memory-m1-local-opt-in-pilot"></a>
## 安全、支援與預設關閉項目

- Repository／Git、驗證、獨立 review 與接受的 platform state 才支持完成結論。
  Worker summary、Goal／thread status、dispatch、exit 0 或單一 helper PASS 都不能取代。
  Commit／push／PR／merge／tag／Release／deploy、平台留言與 review submission 各自保留授權及 gates。
- 不把 credentials、private keys、私人 paths、runtime files、logs、sessions、app state、
  local databases 或 machine-specific config 提交公開 Git；例子只用無敏感 placeholders。
- Memory 與相關 opt-in 預設關閉。`memory-off` 是完整路徑；M0/M1 safety/conformance
  或 synthetic qualification 不證明效益或 production 資格。M2／V3-C 仍需新證據與人工決策；
  沒有自動 recall/write、服務、scheduler、hook 啟用或 PlugMem／Mem0 投入。
- GitNexus、hooks、profiles、qualification store 與本機模型映射各有明確 opt-in 與能力邊界。
  原生 runtime memory／imports 不等於本套 memory contract。Read-only 角色不是權限擴張；
  model 切換或設定檔也不證明既有對話已生效。[進階安全 reference](docs/guides/workflow-reference.md#advanced-boundaries)
  保留各功能限制。
- Hermes 使用獨立 `hermes/catalog.json`／`install-hermes.sh`，Codex plugin／installer
  不會自動裝 Hermes adapters；`shared` 不宣告 Hermes 相容。已有能力、未支援範圍與必要
  native 驗收依[Hermes 指南](docs/guides/hermes-agent.md)；本次沒有擴大 Hermes 支援。
- 不包含一般 presentation/PPTX、未驗證 UI packs、knowledge／vault capture、私人 runtime state
  或 legacy non-Codex workflows。現有 advisory graph 也不代表安裝／修改 Obsidian runtime。

<a id="how-projects-use-these-skills"></a>
## 三個 repository 與專案自己的規範

| Repository | 責任 |
| --- | --- |
| [engineering-workflow-core](https://github.com/jeffery777/engineering-workflow-core) | 純 Markdown 共用工程契約與來源／notices；不含 runtime、validator 或 installer |
| [codex-dev-skills](https://github.com/jeffery777/codex-dev-skills) | Codex 技能、工具、model／effort／profiles、session、驗證、組裝與安裝 |
| [grok-build-dev-skills](https://github.com/jeffery777/grok-build-dev-skills) | 獨立 Grok 接口及其設定、工具／權限／session、驗證與組裝；不由本套代為操作模型 |

兩端各自消費 immutable Core revision／digest，runtime 不追蹤 mutable Core `main`。
Codex 的固定來源、14 檔 snapshot／lock、兩種 digest 與 notices 見
[Core 接法](docs/core-contract-snapshot.md)；檔案缺失、身分／digest／root 不明或不符時，
停止相依工作。Digest 驗證是完整性證據，不自行證明來源信任、runtime 資格或操作授權。

既有執行／review／結案入口依固定 Core 的
[風險與時機](vendor/engineering-workflow-core/contracts/review-and-security.md#review-risk-timing) 及
[證據生命週期](vendor/engineering-workflow-core/contracts/workflow.md#wf-evidence-lifecycle)。
開始與 scope／設計變動即評風險；unknown 不當低風險，高風險及早深入／安全檢查。
最終 Merge Review 核對當前覆蓋，依影響補測／重審／重掃，不機械重做全庫深掃。
摘要／索引可縮短上下文，替代須覆蓋原失敗；未解、間歇、共享或仍引用證據受保護。
缺保存政策／期限就保留；不可逆刪除另須操作當下確認。本次不執行歷史清理。

使用本套的專案保留自己的 `AGENTS.md`、規格、計畫與 provider overlay。
GitLab／其他 provider 不會因安裝技能被套用本 repo 的 GitHub profile。
維護本 repo 才依 [CONTRIBUTING.md](CONTRIBUTING.md) 先 Issue/readback、遠端 ID branch/readback、
fetch、checkout／ownership 核對，再修改；該 repo 專屬流程不隨技能安裝。

<a id="verification"></a>
## 驗證與版本

從 source checkout 使用 tracked resolver：

```bash
# The resolver fails closed unless the tracked .python-version is honored.
./scripts/project-python --version
./scripts/project-python -c 'import sys, yaml; print(sys.executable); print(yaml.__version__)'
./scripts/validate-repo.sh
```

Pinned Python 是 3.12.9，PyYAML 是唯一 Python runtime dependency。Resolver 會拒絕版本不符；
依序選 `CODEX_PROJECT_PYTHON`、repo `.venv`、`pyenv` 或已正確的 `python3`。
失敗先查環境，不改用另一個 Python 安裝依賴，也不複製 `.venv` 到 worktree。
非登入 shell 若找不到 `pyenv`，先在可正常驗證的同一主機、同一 checkout
用上方命令核對版本與 `sys.executable`。在受影響的 shell 中，僅為該次命令指定
已核實的絕對路徑，例如 `CODEX_PROJECT_PYTHON="/verified/path/to/python3" ./scripts/project-python -B --version`。
後續驗證沿用相同前綴。沒有可信的相符版本時停止。

Focused tests、affected shards 與完整 matrix 分別記錄；PR readiness 前需完整 shards，
hosted CI 的 required aggregate 為 `Validate repository`。`--skip-unit-tests` 只略過
embedded unit groups，仍跑 hygiene／validators／evals／catalog／plugin parity；SKIP 不當 PASS。
[進階驗證 reference](docs/guides/workflow-reference.md#verification-reference) 保留 shard 命令及完整 local equivalent。

Repository source/package version 以 `catalog.yaml` 為準，與 installer／plugin manifest 一致。
Release notes 是 point-in-time 準備／歷史紀錄；出版事實須另外查核 GitHub Release metadata
與 annotated tag。離線驗證不證明已出版。完整正式交付依
[exact-head contract](policies/exact-head-merge-review-contract.md) 及專案所選 provider profile；
本 repo 的 [GitHub profile](policies/github-exact-head-enforcement-profile.md) 保留 CI、strict receipt、
專用 App、native-latest 與 merge 前 live readback，check 不把自己算作上游 CI。

明確版本的變更見 [Changelog](CHANGELOG.md)。
[v0.34.0 拆分準備紀錄](docs/releases/v0.34.0-split.md) 是獨立於舊候選的範圍與安裝前提，
保留歷史取消決策；Core v0.1.1 的固定身分見 Core 接法。
[v0.35.1 配套準備](docs/releases/v0.35.1-split.md)不代表已發布、安裝或載入；發行 gates 不由來源版本字串推定完成。

<a id="skills"></a>
<a id="workflows"></a>
<a id="examples"></a>
<a id="loop-engineering"></a>
<a id="gpt-6-daily-routing"></a>
<a id="contribution-guidelines"></a>
## 深入閱讀

- [技能選擇](docs/skill-selection-guide.md)、[使用模型與專案 artifacts](docs/usage-model.md)
- [進階操作、原命令／prompts 與內容 crosswalk](docs/guides/workflow-reference.md)
- [完整 skills 清單](docs/guides/workflow-reference.md#skills-and-workflows)、[examples](examples/loop-engineering.md)
- [主／子代理設定](docs/main-agent-and-subagent-settings.md)、[本機角色映射](docs/guides/local-model-mapping.md)
- [Loop Engineering](docs/loop-engineering.md)、[repo-owned ledger](docs/loop-state-ledger.md)、[Memory contracts](docs/external-memory-contract.md)
- [Runtime 相容與 fallback](docs/runtime-compatibility.md)、[context continuity](docs/context-continuity.md)
- [Release readiness](docs/release-readiness.md)、[roadmap](docs/roadmap.md)、[MIT LICENSE](LICENSE)

<a id="english"></a>
<details>
<summary>English — purpose, quick start, installation and safety</summary>

## English overview

`codex-dev-skills` is an open-source engineering workflow pack for Codex CLI and
Desktop. It takes a bounded objective through planning, implementation,
verification, independent review, documentation and handoff. Skills define
steps and evidence; the active runtime supplies tools. The user and project
retain authority. Installation, a worker summary or green tests alone do not
authorize publication or merge. Full ASD-STE100 conformance is unverified.
Traditional Chinese is shown first. The English link leads to the expandable
summary; select that summary to read this section.

Here, **runtime** means the active environment, tools, version and permissions.
A **profile** is an optional role/model/effort configuration file; its presence
does not prove it works in the active environment. **DoD** means agreed,
verifiable completion conditions. A **formal gate** assesses evidence before
the next stage and grants no new action authority.

### Audience and entry points

Describe the objective in ordinary language; you need not know a skill name.
Each task-performing agent, including the main coordinating agent, selects the
smallest applicable workflow from your intent, project rules and currently
available skills. Explicit skill or method selections remain valid.

The reference table above maps a clear change to `implementation-slice`, unclear
scope to `planning`, read-only feedback to `code-review` or `docs-review`, and
high-risk code to `code-review-deep`. Use `project-delivery` /
`project-orchestrator` for bounded delivery, `task-continuation` /
`milestone-continuation` for saved work, and `merge-review` / `merge-review-deep`
for the complete change-request range. Formal gates make separate evidence
decisions. Select `loop-engineering` for an explicit durable loop, continuation
of an identified active loop, or project policy requiring it for this objective.
Unrelated historical files do not trigger it; ordinary delivery needs no ledger.
Codex delivery and review reports connect requirement sources, preserved conditions
and verification, and include conditional Lesson candidates (none when absent).
Candidates check existing rules first and remain advice, with no automatic storage
or rule change. See the [knowledge policy](policies/project-agent-knowledge-policy.md).
Select `dev-retro` explicitly to review a bounded task. It checks existing rules
first and proposes project, Codex skills, shared Core or personal-instruction
improvements. Personal advice is only for your review. Success can remain ordinary
advice without fabricated V3-A failures or lineage. Delivery, failure and review
do not trigger it automatically. It changes no rules, creates no Issues, publishes
nothing and activates neither loop, memory nor hooks.

Before dependent work, the agent must read the complete selected skill body and
triggered dependencies from that source. Names, descriptions and file presence
do not prove reading. These are skill requirements; verify actual loading and
behavior for the active entry. See the [selection guide](docs/skill-selection-guide.md)
for source resolution, missing components and primitive/gate distinctions, and
the unchanged [prompt examples](docs/guides/workflow-reference.md#prompt-examples).
Review stays read-only unless the user asks for fixes.

### Quick start and installation

From a verified source checkout, run `./install.sh list`, then choose exactly
one distribution path for each Codex profile. The command examples above are
shared by both languages. For the plugin, use `codex plugin marketplace add .`,
`codex plugin add codex-dev-skills@codex-dev-skills-local` and
`codex plugin list --json`. The marketplace selects the narrow generated
`plugin/codex-dev-skills/` package; it excludes untracked checkout state.
Desktop uses the repository marketplace source. `/plugins` is the interactive
CLI browser. Start a new chat/session after installation. Describe the work as
in the natural-language examples above: fix a small bug, review without edits,
clarify missing requirements, or continue the named saved task to its delivery
boundary. Manual selection remains available, for example
`Use code-review on the current working tree.` Selection grants no additional
edit, delegation or external-write authority.

Before installing, updating or removing managed skills, verify that
`codex plugin list --json` works for the same Codex profile. Set `CODEX_CLI`
to an absolute trusted CLI path if needed. Local plugins may coexist when their source and
installed cache can be verified and no skill conflicts exist. Desktop-only
setups without a compatible CLI are blocked. Checks cover the documented
roots only. Preserve files and receipts and follow the
[skill source checks](docs/installer-source-integrity.md#skill-source-checks).

For a new filesystem installation, we recommend `./install.sh install --native`
for everyday development, review and delivery in one CLI or Desktop task.
Use native subagents when available for bounded work. The command selects `codex-review-workflow`,
`codex-delivery-workflow` and `shared-review-gates` in one transaction.
Delivery alone includes gates without review primitives. This selection grants
no tools, isolation or reviewer qualification.

For an existing installation, check the target with `./install.sh status`.
Inspect the three groups with `./install.sh diff --native` before you run
`./install.sh update --native`. A same-version update keeps other groups,
including skills previously installed with `--all`. Cross-version updates must
cover all managed groups. Check the scope of `--all` if you have other groups.
Do not combine selectors. Uninstall requires an existing group or `--all`.

For long projects that need separate workers or a new coordinator, use
`./install.sh install --orchestrated`. It selects review and Desktop workflows
with their dependencies, including CLI handoff and legacy aliases. This covers
the same five standard groups and 28 skills as `--all` today. Only `--all`
automatically includes every standard group. Neither adds optional profiles.
Check the target with `./install.sh status`, then use `./install.sh diff --orchestrated`
before `./install.sh update --orchestrated`. For a version change with managed
profiles, verify the full scope and use `--all`. Do not combine workflow
selectors or use them for uninstall.

The Orchestrator [reports to you](docs/context-continuity.md#user-reports)
when you need to decide and at task end. It explains the options, recommended
choice and reason. It recommends the next step with a reason for unfinished
work and states completion when the agreed objective is verified.

Before each task and after acceptance, the Orchestrator
[assesses the next authorized task](docs/context-continuity.md), its size,
independence and context pressure. Workers report back. For a new coordinator,
the source stops writing and the successor verifies the checkpoint, branch
and revision before taking over. Desktop creation requires an explicit user
request. Messaging another thread needs explicit permission. Installation
grants neither. Finish if no work remains. Recheck sources here if the benefit
of a transfer is unknown.

Choose `codex-cli-session-handoff` separately for independent sessions.
`desktop-delivery-workflow` adds Desktop controls, legacy aliases and the CLI
fallback. Neither `--native` nor `--all` selects `codex-agent-profiles`.
Installing profiles writes runtime TOMLs; preflight first and read back
installed identities. It does not enable candidate routing or select/change
the current chat's main-agent configuration. `./install.sh install --all` and `./install.sh update --all` include
Desktop workflows and need an intentional choice.

Default skills use `~/.agents/skills`, templates use `~/.codex/templates`, and
`CODEX_DEV_SKILLS_TARGET=legacy` retains `~/.codex/skills` without migration or
deletion. Custom skill/template roots require
`CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS=YES`. Do not combine filesystem,
imported or plugin copies with the same skill names. Inspect status/diff
before update; uninstall deletes installed artifacts and requires explicit
confirmation. Fresh installs/managed replacements use 0700 directories, 0600
regular files and 0700 source-executable files, which can remove other local
accounts' access. Unsafe paths/collisions fail closed without silent chmod,
import migration or an overwrite of `~/.codex/AGENTS.md`. Transaction rollback
has bounded guarantees; preserve reported locations after `CRITICAL` and
review recovery manually. See [installation reference](docs/guides/workflow-reference.md#installation-reference)
and [troubleshooting](docs/troubleshooting.md).

Fixed-source updates/downgrades run the current reviewed installer with the
selected `--source` payload, not the old installer. New receipts bind the full
target tuple and file inventory. Legacy `installed.jsonl` cannot prove ownership;
an Agent must assess the actual old installation before assisting replacement.
Force or deleted receipts cannot bypass this check. Cross-version operations
select all managed groups. Success cleans only this transaction's reconstructible
originals; historical backups, unknown data and failed recovery originals remain.
See [fixed-source installation and recovery](docs/installer-source-integrity.md).

Read project instructions, specs, plans and Git state before work. Define
scope, DoD, ownership and verification. Existing explicit authority remains
valid; stop for new scope, destructive actions, risk decisions or unauthorized
external writes. A review or gate grants no new authority.

### CLI And Desktop Entry Paths (English)

Codex CLI enters the shared layer directly. Prefer the active native capability
when its semantics fit. Native subagents are bounded children of current work;
separate user-owned threads/sessions have their own lifecycle and identity.
Reuse native create/dispatch/wait/result operations rather than adding another
controller. The parent still integrates artifacts and verifies completion.
`desktop-thread-delegation` handles only the task already selected by shared orchestration;
it does not choose the next task.

For a truly independent task, first confirm intent and authority, then inspect
the actual CLI/TUI or Desktop namespace/schema, source cwd/host, returned IDs
and start/continuation semantics. Skill installation cannot add runtime tools.
Initial absence requires supported deferred discovery when available; an
incomplete observation stays unknown. Read back an uncertain dispatch before
retrying. Use a manual prompt or contract-preserving fallback when unavailable
or incompatible; do not exchange payloads between surfaces.

When native tools are absent and task authority is explicit, callers may select the separate [public App Server stdio route](skills/cli-session-handoff/references/app-server.md) on the execution host. It supports bounded start, resume and fork operations. Workspace-write requires explicit authority and an exclusive writer. Child tasks do not gain network, Apps/plugins/MCP or publication authority, and plugin skills do not autoload. This route does not restore missing native tools, take over another writer or establish private-clone equivalence.

The CLI shell executor still requires its private clone, expected HEAD,
bounded patch, exact UUID, replay/no-recursion and source readback controls.
Equivalence with another native path has not been proved. The existing executor and native-first selection stay in place; no claim is made that all fallbacks are redundant. CLI `/app` or `codex app <path>` is a surface
transition; it does not change task authority or completion. A Desktop fork
may include an interrupted active turn, so read back ownership and state.

CLI, CLI TUI, Desktop and Bundled CLI each need their own effective tool,
model/effort, permission, source and artifact evidence. A subagent may inherit
the parent sandbox; read-only instructions are not separate OS isolation.
`shared` means common engineering steps, `cli` a CLI entry, `desktop` separate
Desktop controls, and `plugin-dependent` a named plugin/connector dependency.
Desktop compatibility labels do not restrict shared reasoning or subagents
to Desktop. Use the [capability contract](docs/native-runtime-capabilities.md#thread-capability-discovery)
for discovery/authority, and [model policy](policies/model-selection-policy.md)
plus [settings](docs/main-agent-and-subagent-settings.md) for named mappings.

### Safety, support and three repositories

Repository/Git state, verification, independent review and accepted platform
state support completion. Worker/Goal/thread status, dispatch, exit 0 and a
helper PASS do not replace them. Commit/push/PR/merge/tag/Release/deploy,
platform comments and review submissions retain their own authority/gates.
Keep credentials, keys, private paths, runtime files, logs, sessions, app state,
local databases and machine-specific configuration out of public Git. Use
generic nonsensitive examples.

Memory is optional and default-disabled. `memory-off` is complete. M0/M1
safety/conformance and synthetic qualification are not efficacy or production
qualification. M2 and V3-C require new evidence and a human decision. No
automatic recall/write, service, scheduler, hook activation, PlugMem or Mem0
adoption follows. GitNexus, hooks, profiles, qualification stores and local
model mapping have separate opt-ins. Runtime memories/imports are distinct;
model/config changes do not prove an existing conversation changed.

Hermes uses separate `hermes/catalog.json` / `install-hermes.sh` entrypoints.
Codex plugin/installer does not install its adapters, and `shared` does not
qualify Hermes. The [Hermes guide](docs/guides/hermes-agent.md) retains limited
support, unsupported capabilities and required native verification. This
change expands no Hermes support. General presentation/PPTX, unverified UI
packs, knowledge/vault capture, private runtime state and legacy non-Codex
workflows remain excluded; advisory graph output installs no Obsidian runtime.

[Core](https://github.com/jeffery777/engineering-workflow-core) owns Markdown
contracts/provenance/notices; this repository owns Codex skills, tools,
model/effort/profiles/session, validators, packaging and installation.
[Grok](https://github.com/jeffery777/grok-build-dev-skills) owns its independent
interface and qualification; this pack does not operate its models. Interfaces
consume immutable Core revisions/digests, not runtime Core `main`. See the
[14-file snapshot, lock and notices](docs/core-contract-snapshot.md). Missing or
unknown required files/root/trust metadata or mismatched identity/digests stop
dependent work. Integrity does not establish trust, authority or qualification.

Existing execution, review and closeout entries follow fixed Core's
[risk/timing](vendor/engineering-workflow-core/contracts/review-and-security.md#review-risk-timing) and
[evidence lifecycle](vendor/engineering-workflow-core/contracts/workflow.md#wf-evidence-lifecycle).
Assess risk at start and scope/design changes; unknown is not low. High-risk work
needs early deep/security checks. Final Merge Review checks current coverage;
repeat tests/reviews/scans by impact, not a mechanical full-repository deep scan.
Summaries/indexes reduce context; replacements must cover the original failure.
Protect unresolved, intermittent, shared and referenced evidence. Missing retention
policy/period means retain; irreversible deletion needs action-time confirmation.
This update performs no historical cleanup.

Each adopting project keeps its own instructions/provider overlay. Installing
shared skills does not impose this repository's GitHub profile on GitLab or
another provider. Only maintenance here follows [CONTRIBUTING](CONTRIBUTING.md)'s
Issue/readback → remote ID branch/readback → fetch → checkout/ownership → edits.

### Verification and further reading

Use the tracked `project-python` resolver for source checks; Python 3.12.9 is
pinned and PyYAML is the only runtime dependency. It selects
`CODEX_PROJECT_PYTHON`, repo `.venv`, `pyenv`, then an already-correct `python3`,
and rejects mismatch. Diagnose environment resolution before installing
dependencies; do not switch interpreter or copy `.venv` into worktrees.
If a non-login shell cannot find `pyenv`, verify the version and
`sys.executable` in a working shell on the same host and checkout. Prefix
each resolver invocation with `CODEX_PROJECT_PYTHON="/verified/path/to/python3"`,
substituting the verified absolute path. Stop if no trusted match is available.
Record focused tests, affected shards and the full matrix separately. Before
PR readiness, all shards must pass; hosted CI exposes `Validate repository`.
`--skip-unit-tests` skips embedded unit groups, while structural/eval/parity
checks still run. SKIP is not PASS. [Verification reference](docs/guides/workflow-reference.md#verification-reference)
retains exact commands.

Repository source/package version comes from `catalog.yaml` and must match
installer/plugin manifest. Release notes are point-in-time records; GitHub
Release metadata and the annotated tag establish publication separately.
Offline checks do not prove publication. Follow the [exact-head contract](policies/exact-head-merge-review-contract.md)
and selected provider profile. This repository's [GitHub profile](policies/github-exact-head-enforcement-profile.md)
requires CI, strict receipt/readback, dedicated App/native-latest and final
live readback; readiness cannot count itself as upstream CI.

The [changelog](CHANGELOG.md) records explicit version scopes.
The independent [v0.34.0 split preparation](docs/releases/v0.34.0-split.md)
preserves the earlier cancellation decisions and states scope/install prerequisites.
See the fixed Core v0.1.1 identity in the Core guide and the
[v0.35.1 preparation record](docs/releases/v0.35.1-split.md). Preparation does
not establish publication, installation or effective loading. A source version does not complete release gates.

See [usage model](docs/usage-model.md), [advanced reference/crosswalk](docs/guides/workflow-reference.md),
[Loop Engineering](docs/loop-engineering.md), [ledger](docs/loop-state-ledger.md),
[memory](docs/external-memory-contract.md), [runtime compatibility](docs/runtime-compatibility.md),
[context continuity](docs/context-continuity.md), [release readiness](docs/release-readiness.md),
[roadmap](docs/roadmap.md) and [MIT license](LICENSE).

</details>

<details>
<summary>相容與歷史說明 / Compatibility and historical notes</summary>

以下保留舊 README 的點時歷史與舊連結。它們不代表當次 runtime 或出版狀態：
v0.13.0 的 V3-B、v0.14.0 的 default-disabled M0/M1、v0.15.0 的協調改進、
v0.16.2 的雙入口介面、v0.16.3 的 wrapper 退役準備、v0.17.0 的 context continuity、
v0.17.1 的文件一致性、v0.18.0 的 V1 正式退役及 v0.18.1 的後續狀態修正各保留原紀錄。
v0.18.2 的 CLI/MCP 與 CI orchestration 調整亦為歷史，不推定現在能力。
V3-B 的 `evaluationctl.py` 與獨立 replay 產物永久不具 promotion 權；
M0/M1 的 `loop-memory-operation/v0`、`loop-memory-qualification/v0` 各自保留權限界線，
出版不等於啟用、升級或效益證據。V3-A 只提出 evidence-to-proposal；
須另經 human/platform promotion gate，CLI 不能 apply、commit、push、建立 PR、approve、
activate、promote、merge、release、deploy 或外寫。下列 Issue／PR／commit／tag 是共同歷史識別碼。

These are historical records, not live runtime or publication pointers.
V3-B is the v0.13.0 evaluation baseline, with `evaluationctl.py` and independent
replay; its packet cannot promote. The default-disabled M0/M1 safety/conformance
baseline was published in v0.14.0: publication is not activation, promotion, or efficacy evidence.
`loop-memory-operation/v0` and `loop-memory-qualification/v0` retain separate
authority. V3-A is a proposal-only evidence-to-proposal layer behind a pending
human/platform promotion gate. The CLI cannot apply, commit, push, create a PR, approve, activate,
promote, merge, release, deploy, or write an external system.

v0.16.2, published through Issue #161 / PR #162, refreshed independent runtime
adapters. v0.16.3, published through Issue #163 / PR #164, prepared historical
wrapper retirement. v0.17.0, published through Issue #165 / PR #166, added
context continuity; its [paired-run evidence](docs/loops/issue-165/paired-run-evidence.md)
has explicit generalization limits. v0.17.1
published the documentation-coherence patch through Issue #167 / PR #168.
v0.18.0 published the Desktop Runtime Wrapper V1 retirement through Issue #174 / PR #173
at `3b789e2f9749f2643b6fe75397d22f6e21a71ce2`, with annotated `v0.18.0`
tag and non-draft, non-prerelease GitHub Release binding that commit.
Issue #175 / PR #176 published the post-release state-coherence patch at
`b5cb03ae467222215f42c3081cad796ad3a2ecf3`, with annotated `v0.18.1` and
corresponding GitHub Release. The v0.18.2 record preserves the later CLI/MCP
boundary and checks-only CI mode. This repository has no deployment target or publish/deploy workflow;
deployment is not applicable. GitHub Release publication is not deployment evidence.
The retired wrapper is non-executable context, never a runnable integration path.

原生 sidebar preferences／目前任務 worktree 操作仍依各自 reference；不同日期的
runtime evidence 各有界線。Native sidebar preferences and current-task worktree
actions retain their separate references; dated evidence does not qualify another surface.

- [Sidebar preferences](skills/desktop-sidebar-organization/references/preferences.md)
- [Current-task worktree](skills/desktop-project-delivery/references/current-worktree.md)
- Runtime evidence: [2026-10-14](docs/codex-runtime-compatibility-evidence-2026-10-14.md), [2026-09-29](docs/codex-runtime-compatibility-evidence-2026-09-29.md), [2026-09-25](docs/codex-runtime-compatibility-evidence-2026-09-25.md), [2026-09-24](docs/codex-runtime-compatibility-evidence-2026-09-24.md), [2026-09-19](docs/codex-runtime-compatibility-evidence-2026-09-19.md), [2026-09-17](docs/codex-runtime-compatibility-evidence-2026-09-17.md), [2026-09-16](docs/codex-runtime-compatibility-evidence-2026-09-16.md)
- [v0.15.0 historical record](docs/release-notes-v0.15.0.md), [V1 retirement](docs/desktop-runtime-wrapper-v1-deprecation.md)
- [完整內容與舊章節對照 / Complete content crosswalk](docs/guides/workflow-reference.md#content-crosswalk)

</details>
