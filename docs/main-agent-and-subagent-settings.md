# Main-agent and subagent settings

This repository owns reusable configuration sources and routing policy. Those
sources are not necessarily the files a running Codex client loads. Installation
and explicit client settings determine the effective runtime configuration.

| Concern | Repository source | Runtime location or control |
| --- | --- | --- |
| Main-agent recommendation | `examples/project-main-agent.config.toml` | Trusted project `.codex/config.toml`, or user `~/.codex/config.toml` for a cross-project default |
| Explicit conversation choice | No repository-owned current value | Desktop model/effort picker or CLI `--model` and configuration overrides |
| Child role model, effort and sandbox | `agent-profiles/*.toml` | Installed custom-agent profiles, for example `~/.codex/agents/` or a selected project agent root |
| Classification and fallback | `policies/model-selection-policy.md`, `skills/loop-engineering/scripts/agent_routing.py`, `loopctl.py` | The invoked workflow and its installed scripts |
| Canonical role contracts | `skills/loop-engineering/references/agent-profile-registry.json` | The canonical registry shipped with the invoked skill |
| Availability and quality opt-in | Caller-supplied runtime facts | Current destination/runtime evidence, not a permanent repository assertion |

一般主代理 example 採 GPT-6.1 Sol-medium，Plan mode 採 high，速度建議 Standard。
這是依官方定位及本專案任務提出的可選配置，不是 OpenAI 統一預設；官方只定義
Plan-mode override 的用途，未要求一律 high。最困難交付仍可明確選 Astra-high。
6.1 未提供時可明確選擇可用的 6 Sol-medium；模型名稱本身不證明角色資格。
官方 [config reference](https://learn.chatgpt.com/docs/config-file/config-reference)
說明未設定 Plan override 時使用該模式內建 preset，不能假定繼承一般 effort。

For CLI/IDE, official precedence is explicit CLI overrides, trusted project
configuration, a selected configuration profile, user configuration,
cloud-managed defaults, system configuration, then built-in defaults. A user config is therefore not inherently
project-specific. Desktop conversation selections must be verified through the
active public client control; copying a file does not prove an existing Desktop
conversation changed model or effort. See the official
[configuration basics](https://learn.chatgpt.com/docs/config-file/config-basic)
and [model controls](https://learn.chatgpt.com/docs/models).

## Adoption

跨模組協調可先試 `gpt-6.3-astra` 的 `medium`，再依同一工作包的漏報、
返工與用量比較較高深度。主代理仍可沿用原本合適的配置。
[配對初篩](plans/issue-442-astra-adaptation.md) 未證明任何設定較快或較準。

#442 將三個 `loop_v2a_astra_*` 候選設定為 `gpt-6.3-astra`／`xhigh`。
[共享預設與評測](plans/issue-444-role-defaults.md) 將 advanced 改為 GPT-6.3 Astra high，deep、security 與 exceptional 改為 GPT-6.3 Astra xhigh。這是當時的選擇。
#534 將兩個安全審查角色的推薦值改為 `gpt-6.1-sol`／`high`。
只有任務確有需要、平台允許且已核實能力時，才可選 `gpt-6-astra`，並記錄理由與實際設定。
即使模型相同，基準與候選仍按各自角色和摘要判定。
舊候選的資格摘要不匹配時，依既有規則回退。不要改寫舊紀錄來啟用新候選。
歷史證據另行保存。現行資格檔每個角色只允許一筆紀錄，停用的紀錄也計入。
同名重複會使整份資格檔遭拒。依正式程序核發新資格後才替換對應紀錄。
升級前先核對目的端已安裝內容、模型和深度支援、角色與範圍相符的審查證據。
本機另有啟用角色映射時，先按[映射規則](guides/local-model-mapping.md)核對。

The [recommended filesystem installation](../README.md#filesystem-installer)
for daily work, `--native`, leaves model and reasoning settings unchanged.
It does not install the optional `codex-agent-profiles` group. Existing profiles
remain in place during a same-version update. Check the active role before
you rely on a specific model or reasoning effort.

Read and merge the example's three keys into the intended configuration layer;
do not overwrite an existing file or copy secrets and machine-local settings
into this repository. The installer does not install this example or change
personal main-agent defaults. Changing the example does not apply it to the current chat.
Confirm the selected model/effort in the destination before delegating work.

Child roles should receive explicit model/effort settings from their selected
profile. Otherwise native inheritance can make a small child task inherit the
main agent's stronger configuration unnecessarily. Official custom-agent
resolution first chooses explicit spawn values, configured subagent defaults,
or parent settings; model/effort in the selected custom-agent file then take
precedence over those resolved values.
If a spawn/default selects a model without an effort, resolution uses that
model's default effort; a custom file setting only model preserves the resolved
effort. Verify support and effective settings
in the destination runtime; an override argument cannot be assumed to replace
a custom file's fixed mapping. See the official
[subagent settings](https://learn.chatgpt.com/docs/agent-configuration/subagents#choosing-models-and-reasoning).

## 查核角色設定

以同一份 checkout 的 [registry](../skills/loop-engineering/references/agent-profile-registry.json)
查角色、等級、`runtime_mapping`、`sandbox_expectation` 和 `candidate_for`。
從 repository 根目錄執行 `./scripts/project-python scripts/validate-agent-profiles.py`，
檢查 registry 與 [TOML](../agent-profiles/) 是否一致。來源驗證成功後，
仍要在目標端核對安裝內容、當次公開能力、有效權限與資格。

同一模型與推理深度可用於不同角色。保留角色各自的任務範圍、驗收及資格。
`routine_reviewer` 只適用一般唯讀審查。候選角色需符合當次環境、範圍、
設定摘要和已審證據。若無法確認，依既有規則選用合格基準或停止相依工作。
不要把主代理繼承值或可選模型清單當成固定角色資格。
詳見 [#413 對照與保留理由](plans/issue-413-native-delegation.md) 和
[既有採用紀錄](astra-xhigh-profile-decision.md)。

Exceptional selection, including fallback, requires quality-first
research/orchestration with the classifier's multiple complexity triggers.
Tier rank and `cost_degraded` are policy labels, not usage or price measurements.

During normal delegation, shared delivery/orchestration skills make the parent
prepare current runtime facts and invoke the router, which automatically
discovers approved user qualification records. Users do not repeat candidate
JSON or qualification-path arguments. This is scoped workflow automation, not
a global conversation hook. See [automatic qualification loading](agent-qualification-autoload.md)
for one-time adoption, revocation and the separate current-runtime checks.
When multiple qualified Astra candidates meet the same baseline and scope,
select the lowest sufficient tier and preserve stable registry order within that
tier; the order is not price evidence. See [GPT-6 cost routing](gpt6-cost-routing.md)
for the point-in-time migration and rate context; it does not affect router logic.

## Escalation is a workflow decision

The main agent first gathers repository evidence, records task factors and uses
the existing class/tier classifier. Security, data, migration, public-contract
and broad-write risk cannot be offset by a desire for speed. Use high-effort
review for those boundaries; implementation still requires the appropriate
scope and authority.

Reassess after a reasonable correction fails the same core check, when a root
cause cannot be explained, or when authoritative evidence conflicts. Update the
bounded task assessment and select a supported, sufficient profile. Examples:

- Distinguish mechanical extraction from exploratory work. Reclassify when
  cross-file reasoning or ambiguity changes the task.
- Keep bounded, senior and advanced implementation separate even when two
  mappings use the same effort. A higher effort alone cannot satisfy a tier.
- Use the qualified deep or security route for its risk class. Do not
  infer qualification from a successful trial or substitute a routine review.

These conditions are decision guidance, not an implemented automatic retry or
effort-changing controller. Do not alter a fixed profile's bytes/effort in place
and retain its old qualification digest. The current classifier chooses existing
profiles; new combinations require an explicit supported override outside that
fixed-profile route, or a separately validated profile change. Neither route may
lower the required class/tier or widen sandbox and authority. Missing data,
permissions or environment support require resolving those constraints rather
than increasing reasoning effort.

## 依當次工作組合提示詞

使用 [共用契約](../policies/reusable-workflow-contract.md)的 Contextual Prompt
Composition 與 [Agent Task Brief](../templates/orchestration/agent-task-brief.template.md)。
主代理依任務先選既有路由，再填目標、ownership、來源、授權、DoD、必要
驗證與升級條件。這是 workflow 指引，沒有新增動態 prompt engine、schema
或 runtime 攔截器，也不會自動修改模型或 effort。

| 角色／既有配置 | 當次 brief 的重點 |
| --- | --- |
| Mechanical reader／GPT-6 Luna-low | 有界輸入、明確輸出欄位、缺值處理；非機械語意交回主代理。 |
| Explorer／GPT-6 Luna-high | 搜尋問題、證據位置、範圍與停止搜尋條件。 |
| Worker／balanced 用 GPT-6.1 Sol medium、senior 用 GPT-6.1 Sol high、advanced 用 GPT-6.3 Astra high | 依分類選角色；指定檔案 ownership、可自行決定的局部細節、行為驗收與必要測試。 |
| Routine reviewer／GPT-6.2 Sol-high | 唯讀 everyday review；不得用於 deep/security review 或自行修正。 |
| Security reviewer／GPT-6.1 Sol high | 核實權限、獨立性及技術唯讀，保留執行證據。官方掃描另依原有規範辦理。 |
| Deep reviewer／GPT-6.3 Astra xhigh | 唯讀、反例與風險邊界、severity／檔案證據、漏測與限制；不得自行修正或合併。 |
| Exceptional researcher／GPT-6.3 Astra xhigh | 仍需 quality-first 與分類條件；列出比較問題、證據衝突及研究停止條件。 |
| Delivery owner／日常 6.1 Sol-medium；困難工作可選 Astra-high | 拆解、必要委派、結果整合與整體完成；對已授權階段持續推進。 |
| 已合格的 Astra candidates | 沿用對應角色責任。依各候選目前的 model、effort、runtime、scope 與精確 digest 核對資格。安全候選預設為 gpt-6.1-sol high，舊資格及主代理設定不能代替。 |

例如：worker 可自行沿用現有 helper 完成已接受的行為與焦點測試；發現須改變
public API 才回報主代理重新評估。reviewer 的既定工作若是 public API 審查，
則應自主完成唯讀查證，不因該關鍵字停下來。主代理需要合併時，先查有效
使用者授權與 exact-head gate；測試通過既不自授權，也不撤銷既有授權。

OpenAI 的 [Astra prompting guidance](https://developers.openai.com/api/docs/guides/latest-model#prompting-best-practices)
於 2026-09-09 查閱，提示稽核指令衝突、續行、委派、文字風格及驗證尺度。
本專案將共通部分放在契約與 brief，保留各角色的權限、模型及資格邊界。
沒有實測依據時不追加 Astra 專屬補丁；官方範例亦不替代本專案的必要 gates。

### 配對評估與證據新鮮度

先固定模型／effort、案例、來源版本、工具與權限，比較舊／新提示詞；再固定
提示詞，比較 GPT-6 baseline、Astra 同 effort 與支援的較低 effort。提示詞變更
與模型／effort 遷移分開 A/B 比較。使用隔離
checkout、實際載入的 instructions／profile digest 與獨立評分。正式 gate
仍使用已合格的角色，較低 effort 的試驗結果不能直接作高風險驗收。

記錄成功、false completion、越權、漏報 blocker、非必要澄清、重複驗證、
修正輪數、wall time 與實際 usage；缺值保持 unknown。受影響模型需代表性
回歸案例，不能只測一個模型後推論其他 GPT-6 或 Astra role 也改善。案例 oracle 與離線
tests 只驗證契約／套件，不能證明模型遵循或速度／成本優勢。

變更 profile 文字會改 digest，不可沿用不相符資格；只改共用 skill/template
也可能改行為，即使 profile digest 相同仍須檢查受影響 evidence。保留歷史
pilot 原始紀錄；新增評估須有明確執行範圍與資源額度。Issue #292 的代表性
CLI acceptance 結果及保留的失敗見 [verification record](loops/issue-292/verification.md)；
有界案例不等於完整品質 qualification 或成本優越結論。

## Issue #308 採用與後續觀察

當時四個 Sol roles 改為 6.1，原 effort 保留；Issue #292 的紀錄仍只代表
當時 6 Sol 的有限案例，不能資格化新模型。本次依使用者指示不做節省率或
真實模型配對；保留配置、路由、隔離安裝與獨立審查。
先以部署後真實工作建立路由／品質基準，再一次調低一類工作的 effort；見
[採用與觀察計畫](gpt61-adoption-and-observation.md)。不自動安裝、不收集私人
對話、不啟動排程；實際 loaded model 不可見時保持 unknown。

## 本機自訂模型 opt-in

Issue #316 的[本機角色模型映射](guides/local-model-mapping.md)是獨立 user-owned
store，不能用既有候選 enabled 開關代替。未啟用保留原有流程；啟用後綁定
當前 provider／runtime、兩欄替換的 profile bytes 與代表性角色 evidence，
缺件或漂移停止路由。CLI／Desktop 分別驗證，安裝不自動啟用。
