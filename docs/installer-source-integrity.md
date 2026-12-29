# 固定來源安裝與回復 / Fixed-source installation and recovery

## Issue #536 的 v0.51.1 版本清冊

第 54 筆由提交 `2e6f073c361afebaedb95286f663dda772bf8434` 產生。
`catalog.yaml` 的 SHA-256 為 `bd36bd17a7ef1bc3c73e2e22444790264d580504bd25e14ef43ec8d1b3f35bdf`。
與第 53 筆相比，六群組的受管檔案、模式、相依關係及 Core 都相同。
安裝器本身在來源目錄執行。即使既有技能內容一致，也須使用含第 54 筆的新安裝器，
才能核對此版本與相容外掛。新舊來源都須保留完整且乾淨的 Git 工作樹。

請先暫停其他安裝與外掛更新。從新版安裝器目錄執行
`./install.sh update --all --source <核准來源目錄>`。回退時指定原來的來源，
再升級時指定新版來源。v0.50.0 與 v0.51.0 標籤分別對應第 46 與 52 筆。
每步核對實際提交、清冊摘要、受管檔案及收據。遇到來源衝突時保留現場，勿刪除其他外掛。

## Issue #534 的安全審查角色推薦值

第 53 筆固定來源為 `a0e4dada40ccd7b3d12b3d7c0783dca7d6250820`，
`catalog.yaml` 的 SHA-256 為 `327743982920e16cb89e6bd8e3ebe33874a24dd3561f1d788c2361f19fcfa725`。
第 52 與 53 筆的版本皆為 0.51.0。受管差異限兩份安全審查角色、選模政策、
角色登錄檔與路由指引。兩個角色都推薦 GPT-6.1 Sol high，仍須分別核對資格。
角色名稱不代表實際執行的模型。請依[選模政策](../policies/model-selection-policy.md)核對適用條件。

使用含第 53 筆的安裝器，以 `update --all --source <已核准的固定來源目錄>` 更新。
回退時使用第 52 筆對應的原來源，再升級時指定第 53 筆對應來源。
每步核對收據中的實際提交、清冊摘要及受管檔案。角色檔變更後，舊摘要的資格證據不能套用至新檔。

## Issue #529 的 v0.51.0 版本清冊

第 52 筆由提交 `1291e6d5d9791e2a6ac551c1fe5784785d803a1e` 產生。
`catalog.yaml` 的 SHA-256 為 `5d762cf3b42ab32afe0fdae0360c18872ba89fbc08c8425d016fb3bdef9f1144`。
與第 51 筆相比，版本和清冊摘要更新，六群組的受管檔案、模式、相依關係及 Core 皆相同。
v0.50.0 標籤對應第 46 筆，與第 51 筆的受管內容不同。

已被取代的 PR #530 舊候選清冊不受支援。
使用含第 52 筆的安裝器，先獨立核准實際安裝來源的提交，再按[版本說明](releases/v0.51.0-split.md)
執行全群組更新。安裝器依清冊摘要比對受管內容。收據中的來源提交須符合核准的實際提交，
不能只比對版本字串或清冊的產生提交。回退時指定原來的固定來源，再升級時重新核對全部群組。
回退至 v0.50.0 標籤後不能依賴後續加入的來源衝突防護或 v3 審查證據檢查。

## Issue #523 的審查執行設定與維護恢復

第 51 筆沿用 v0.50.0，固定來源為 `b38ee19ed7b5ae802cbf0842cfbb455eec2d663d`，
`catalog.yaml` 的 SHA-256 為 `f452933ac98851bea051de4c7cb66bc0ccee5db3ec5cfe223ed165bec102cc3b`。
相較第 50 筆，受管檔案僅更新 `scripts/review_execution.py`
及 `policies/github-exact-head-enforcement-profile.md`。

使用含第 51 筆映射的安裝器，以 `update --all --source <固定來源目錄>` 更新。
回復時指定第 50 筆來源，再升級時指定第 51 筆。各步核對收據中的來源提交、
清冊摘要及實際檔案。回復後舊執行器不能採計自訂配置的新格式執行紀錄。
更新本機檔案不會改變主線信任來源或授予維護權限。請依
[執行指南](exact-head-merge-gate-app.md) 核對生效版本，保留歷史收據。

## Issue #518 的共用核心來源核對

第 50 筆沿用 v0.50.0，固定來源為 `0b8196b4db972e77bbe338a3ee2981e67200d3e0`，
`catalog.yaml` 的 SHA-256 為 `eaeaf205e94e0e53a619d022e459ea4c4a2d3561b982f448e11d1a33460cb8d4`。
相較第 49 筆，受管檔案僅更新 `skills/loop-engineering/scripts/loop_core.py`
及 `skills/loop-engineering/references/security-scan-recovery.md`。

使用含第 50 筆映射的安裝器，以 `update --all --source <固定來源目錄>` 更新。
回復時指定第 49 筆來源，再升級時指定第 50 筆。每次核對收據的來源提交、
清冊摘要及實際檔案。回復後舊核心缺少此次防護。執行前仍須獨立核對來源，
不得以填入 `source_conflict: false` 取代核對。來源不明或衝突時停止相依操作。

## Issue #512 的原生掃描報告核對

第 49 筆沿用 v0.50.0，固定來源為 `3602c538e28412a1fcb289d16c78d3e5395b39f0`，
`catalog.yaml` 的 SHA-256 為 `9d4ff5c2c5bb8985a5d2694bb1c3b3052a1643b249b68cd3dc72ee129807d8a9`。
相較第 48 筆，受管檔案僅更新 `scripts/review_execution.py`。正式掃描仍須人工啟動。

使用含第 49 筆映射的安裝器，以 `update --all --source <固定來源目錄>` 更新。
回復時指定第 48 筆來源，再升級時指定第 49 筆。每次核對安裝收據的來源提交、
清冊摘要及實際檔案。回復後的舊執行器不能為要求新版原生掃描證據的控制器
產生有效收據。請依[人工核對流程](exact-head-merge-gate-app.md#verify-a-manually-launched-native-diff-scan)
使用相符的受信任版本重新核對，保留歷史收據。

## Issue #510 的安全證據範本

第 48 筆沿用 v0.50.0。固定來源提交為 `c0a3a50268a0bfcc6c945c77eb4f7da1b40b7a87`，
`catalog.yaml` 的 SHA-256 為 `000fb734218e535629b882ffe4e163ca5be4ff6b269ca5d9c560ed46d1c4477b`。
與第 47 筆相比，受管檔案只有實作計畫、整合審查和合併審查三份範本的內容改變。
這些提示協助人工核對證據，不會執行掃描或自動放行。

請用第 48 筆映射符合上述提交與摘要的安裝器，搭配 `update --all --source <固定來源目錄>`
更新所有受管群組。上述固定來源提交本身尚未包含這筆映射。
回復時指定下節第 47 筆的來源，再升級時重新指定第 48 筆。
每次核對收據中的來源提交、清冊摘要與實際檔案。回復會移除新增提示，
既有審查、掃描與授權要求仍然有效。

## Issue #484 的 v0.50.0 審查執行紀錄

第 47 筆與第 46 筆同為 v0.50.0。請核對來源提交及 `catalog.yaml` 的 SHA-256。

| 映射 | 已審來源提交 | Catalog SHA-256 |
|---|---|---|
| 47 | `d73b6b22db9f85d61c0ea26e54fe8b49af9ecf63` | `4bb04af3308c00f3032e097097ec547fb1a62fcc00aa378695c48c393e3ccc1a` |
| 46 | `5e594286b36bd05b3d1017edc14b6812ac79ddea` | `c25119fdec93ad4e2bbe365b958580ad025d0a9cd0e6c04f74c481207f652558` |

請用含這兩筆映射的安裝器，以 `update --all --source <固定來源目錄>` 一併更新受管群組。
回復到第 46 筆會移除共用範本中的 `scripts/review_execution.py` 及三份
`loop_v2a_` 審查角色範本（routine、deep、security），並還原原有的驗證程式。
這些範本與另行選用的代理設定分開管理。回復後無法用舊版工具產生 v3 執行證據。

## Issue #464 的 v0.50.0 升級與回復

第 46 筆映射固定於 `5e594286b36bd05b3d1017edc14b6812ac79ddea`，保留前 45 筆。
依[版本說明](releases/v0.50.0-split.md)使用 v0.50.0 安裝器更新全部六個受管群組。
先升級，再指定原 v0.49.0 固定來源回復，最後重新升級。逐步核對恢復模組、
檔案模式、收據及非受管資料，另驗證收據失敗復原。離線事件與工作階段資料不隨套件安裝。

## Issue #462 的 v0.49.0 升級與回復

第 45 筆映射固定於 `a8052491c7137236cccea7db6a213038a7f897df`，保留前 44 筆。
依[版本說明](releases/v0.49.0-split.md)使用 v0.49.0 安裝器更新全部受管群組。
回復時指定原 v0.48.0 來源，再重新升級。逐步核對任務協調模組、檔案模式、
收據與非受管資料。離線情境與實際授權紀錄不隨套件安裝。

## Issue #460 的 v0.48.0 升級與回復

第 44 筆映射固定於 `63d3cafa67aafd940d62386f02d2775245976f70`，保留前 43 筆。
依[版本說明](releases/v0.48.0-split.md)用 v0.48.0 安裝器更新全部受管群組。
回復時指定原 v0.47.0 來源，再重新升級。每一步核對證據圖模組、檔案模式與收據，
保留非受管資料。安裝流程不匯入使用者的證據快照。

## Issue #458 的 v0.47.0 升級與回復

第 43 筆映射固定於 `339a7fc27c27a491d8b55b08f30ff8af3c71cf03`，保留前 42 筆。
依[版本說明](releases/v0.47.0-split.md)使用 v0.47.0 安裝器更新全部受管群組。
回復指定原 v0.46.1 來源，核對任務圖模組隨版本增減、共用政策及收據。
僅回復受管檔案，不改寫專案的帳本和任務清單。

## Issue #456 的 v0.46.1 升級與回復

第 42 筆映射固定於 `6f671f28462662437cd028c0f6c1d5641a00713f`，保留前 41 筆。
本版補強模型選用政策與協調者入口，Persistent 條件、角色及 Core 不變。
依[版本說明](releases/v0.46.1-split.md)使用 v0.46.1 安裝器更新全部受管群組。
回復時指定原本的 v0.46.0 來源，核對受管檔案和收據。

## Issue #452 的 v0.46.0 升級與回復

第 41 筆映射固定於 `a721d279a7ebf5e6bb7b27ee17df1c8417876653`，保留前 40 筆。
本版更新五個技能入口與共用審查規範，角色及 Core 不變。
依[版本說明](releases/v0.46.0-split.md)從 v0.46.0 安裝器更新全部受管群組。
回復時選擇原本的 v0.45.1 來源，核對檔案與收據。

## Issue #450 的 v0.45.1 升級與回復

第 40 筆映射固定於 `67e50b1f61970c4fdc9bc74bbef3d5a725ccbe4e`，保留前 39 筆。
第 39、40 筆的受管檔案與 Core 相同，版本與清冊摘要不同。請使用
[v0.45.1 安裝器](releases/v0.45.1-split.md)切換全部受管群組，回復時指定
原本的 v0.45.0 來源，並核對收據中的版本、來源提交及清冊摘要。

## Issue #448 的安裝器效能與交易驗證

安裝器合併同一操作中的 Python 呼叫，減少重複啟動直譯器的時間。
取得交易鎖後仍重新產生計畫，逐次檢查目錄與檔案身分。暫存或備份與目的地
位於不同檔案系統時，交易仍會停止。角色收據逐列計算摘要後才開啟暫存路徑寫入。
若狀態目錄含多餘的斜線或 `./`，角色收據仍依清冊規劃時的路徑格式查找。
這些變更不影響來源選擇、受管群組或更新與回復的操作方式。

## Issue #446 的 v0.45.0 升級與回復

第 39 筆映射固定於 `521d93f6d330829009c70d1dc2a8341670de1565`，保留前 38 筆。
第 35 筆對應 v0.44.0 正式版，第 38 筆對應 #445 合併內容。後者與第 39 筆的
受管檔案相同，仍要更新並核對收據中的來源提交和清冊摘要。請依
[版本說明](releases/v0.45.0-split.md)預覽，以能識別兩端的安裝器明選來源，
涵蓋全部受管群組。回復時依原收據選擇來源，避免誤選同版號的其他內容。

## Issue #444 的共享角色預設

第 38 筆映射固定於 `cde49286d6d8f236c4382f92c344091f0c3b8f5a`，保留前 37 筆。
兩筆版本同為 `0.44.0`，以清冊摘要及來源辨別。已有角色群組時，更新及回復
都應以認得兩筆映射的安裝器執行 `update --all --source <已核對的來源>`。
角色目錄中只有五個基準檔案變更。三個候選仍依各自資格決定能否選用。
詳見[配對觀察](plans/issue-444-role-defaults.md)。映射本身不表明已發行或已安裝。

## Issue #442 的 Astra 候選與委派指引

第 37 筆映射固定在 `ca9d3944000e62b4ac1a72ee07cee9e8df614ed0`，保留前 36 筆。
與第 36 筆同為 `0.44.0`，但受管內容和 catalog 摘要不同。升級與回復都要涵蓋
所有已受管群組。已安裝角色時請包含角色群組。保留舊資格證據，升級不會核發
新資格，回復時也要重新核對適用性。詳見[角色設定](main-agent-and-subagent-settings.md)。

## Issue #440 規劃技能的安裝路徑

第 36 筆映射固定在 `5d838d228a4eb0074171876a7850e31c905b40dd`，保留前 35 筆。
相較第 35 筆，受管檔案僅變更 `planning/SKILL.md`，加入 filesystem 安裝的契約載入提示。
兩者的版本都是 `0.44.0`，請依來源提交及 catalog 摘要辨識。
更新或回復時，請使用能辨識兩筆映射的安裝器，涵蓋所有受管群組。

## Issue #432 交接保護與委派決策

第 35 筆映射固定在 `2cd8911d423341e338209691149cc668ab17e593`，保留前 34 筆。
v0.44.0 與第 34 筆受管檔案相同，與 v0.43.0 正式版（第 32 筆）相比則包含
下列 #430 和 #428 的變更。回復至舊版會失去這兩項保護。

請使用能辨識兩版收據的 v0.44.0 安裝器執行升降版。先核對所有受管群組，
再依[版本說明](releases/v0.44.0-split.md)預覽並指定乾淨的目標來源。
產製及核對清冊時使用已驗證的 Git，排除 Git 環境覆寫、停用替換物件，
並在乾淨副本獨立執行 `./scripts/project-python -B scripts/sync-installer-catalogs.py --check`。

## Issue #430 委派與限制衝突

第 34 筆映射固定在 `7e3e2186838ae7f6cab33c5fef4c8aa0053089a1`，保留前 33 筆。
受管檔案僅變更共用工作流程契約與工作指令範本。新舊來源均為 `0.43.0`，
請以來源提交和 catalog 摘要辨識。更新或回復時須涵蓋所有受管群組。
回復後會失去這次新增的委派取捨與限制衝突回報指引。

## Issue #428 交接結果與選模建議

第 33 筆映射固定在 `9a594299e69dc1c9ffeaef377900fb77819a6cfb`，保留前 32 筆。
新舊來源同為 `0.43.0`，請以收據中的來源提交和 catalog 摘要辨別。
這次更新涵蓋 CLI 交接與共用的選模建議。請先保留原來源及收據，
核對所有受管群組，再一起更新或回復。回復後會失去新的結果與歷史核對，
應停止依賴這些檢查的重試。更新不會啟用自動選模。

## Issue #425 追加 0.43.0 固定來源

第 32 筆映射綁定 `61d156bcff3d195331ae0bbc714e201f1c60d106`，保留前 31 筆。
相較於第 31 筆，版本與發版說明連結改變，受管檔案、模式、群組及 Core 相同。
從 v0.42.0 正式版更新時，會一併取得其後的交接指引、計畫驗證與 GitNexus 修正。

更新及回復都須涵蓋所有受管群組。先確認原收據、來源提交和檔案完整性。
五個標準群組可用 `--orchestrated`，另有受管角色時先核對 `--all` 的範圍。
請保存舊來源以備回復。切換映射不會變更個人模型或授予索引刷新權限。

## Issue #423 接收端資格核對

第 31 筆映射固定在 `82ae4b9e6dd77be09eb6ca3389b21cdfc5e67f44`。前 30 筆保持不變。
相較第 30 筆，受管內容僅更新共用交接規範、協調者技能及 CLI、Desktop
的接手指引。兩者同為 `0.42.0`。更新或回復時請選取所有已受管群組，
核對收據中的來源提交與 catalog 摘要。映射不會變更個人模型設定。

## Issue #421 有序計畫交接

第 30 筆映射固定在 `9692b8cb061a182ca3dc705f960f64e005bc8a41`，保留前 29 筆紀錄。
此版本更新計畫交接的共用規範、範本、技能與驗證程式。來源與前一筆同為
`0.42.0`，請以 catalog 摘要和來源提交辨識。跨摘要更新與回復都要包含所有
已受管群組。請先保存更新前的收據與對應來源，完成後核對收據、受管檔案及
非受管資料。映射本身不會安裝套件或啟動交接。

## Issue #419 的 GitNexus 固定來源

第 29 筆映射綁定 `076f02918b776e19ddd795e4c7e2d9a555ee5aa9`。前 28 筆保留。
第 28、29 筆的版本均為 `0.42.0`，安裝器用 catalog 摘要區分兩者。
受管內容只有 `skills/loop-engineering` 下的 `scripts/gitnexus_adapter.py`、
`scripts/gitnexus_hook.py` 與 `references/gitnexus-runtime.md` 改變。
Core、群組、檔案清單及執行權限維持不變。

兩個來源之間更新或回復，須一次選取所有已受管群組。核對收據中的來源
revision 和 catalog 摘要，僅比對版號無法區分這兩份內容。新增映射不會
啟用 Hook、更新本機索引或發布版本。

## Issue #417 追加 0.42.0 固定來源

第 28 筆映射綁定 `498bd43a8db7f7925a2e090f8e45f439de7591a6`。前 27 筆保持原值。
相較於第 27 筆，版本和發版說明連結改變，受管群組、檔案內容與模式、Core 均相同。

從 `0.41.2` 或 `0.41.3` 跨版更新及回復時，須涵蓋所有已受管的群組。
先核對來源和安裝範圍。若只更新單一群組而漏掉其他受管群組，安裝器會拒絕操作。
安裝收據寫入失敗時，須還原原有內容並保留非受管檔案。來源映射本身不證明已安裝。

## Issue #411 追加 0.41.3 固定來源

第 25 筆映射綁定已審查的來源提交 `65c846dd961090fa18d672d13b5fef83845fdb0a`。
該提交將來源與封裝版本升至 `0.41.3`，納入 #410 的 CLI 回執修正。
相較於第 24 筆，受管檔案的內容、執行權限與清單相同。前 24 筆映射保持原值。

從兩個已登錄的 `0.41.2` 來源升級或降回任一來源時，須一併更新所有
已受管的群組。收據記錄實際選取的 Git HEAD。若只有映射、測試或非受管
文件不同，該 HEAD 可以與上述已審查的來源提交不同。這筆映射不代表
已發布或安裝。

## Issue #407: 0.41.2 接口相容性映射

Issue #407 追加第 23 筆固定來源映射：source/package `0.41.2` 綁定實際已審
payload commit `5e1b8e98228968973f5aeaf5a15ab14d98e4e55f`。該 payload 補 Desktop history 的
project／cursor 條件、CLI 0.174 固定 Never config 修補、繼承說明、契約測試與候選配套；共享
Core v0.5.0 完整 31 檔、App Server executor 與 installer 執行邏輯不變。
前 22 筆映射保持原值，mapping 不修改最終 A2 的 catalog、受管 bytes／modes／清冊。
原 A 在登錄前因 D-01 被取代；相同 catalog 的舊 A payload 不符合本映射，必須拒絕。

Receipt 繼續記錄實際選取的 HEAD，與 reviewed payload commit 分開。
0.41.1 到 0.41.2 及回復須涵蓋全 managed groups、雙向單群組拒絕、profiles
與非受管資料保留、receipt／payload／Core 核對與代表性 receipt 失敗回復。
此點時映射不證明發布、安裝、session 載入或 runtime 資格；Tag／Release
仍保留使用者最後確認，歷史映射與 release notes 不回寫。

## Issue #405: 0.41.1 維護修補映射

Issue #405 追加第 22 筆固定來源映射：source/package `0.41.1` 綁定實際已審
payload commit `8ac16b5616a185c2a999712cf1b059c0aac13fec`。該 payload 同步 catalog、
installer 與 plugin 版號及候選文件，納入既有 Desktop／worktree 指引、controller
及 runner 修補；CLI executor、Core v0.5.0 完整 31 檔與 installer 執行邏輯不變。
前 21 筆映射完整保留，沒有以驗證 snapshot 作正式 pin。

Mapping 提交保持上述 payload 的 catalog、受管 bytes／modes／inventory 不變。
Receipt 記錄實際選取的 HEAD，可與 reviewed payload commit 不同。兩個已註冊
`0.41.0` 來源至新版本及回復，均須包含全部 managed groups；profiles 維持
明確選用，非受管內容保留。此點時映射不證明已發布、已安裝、已啟用或任意
runtime 已取得資格；實際 tag 與任何 draft／正式 Release 仍須使用者最後確認。

## Issue #401: 0.41.0 adapter mapping / 接口維護映射

Issue #401 追加第 21 筆固定來源映射：source/package `0.41.0` 對應已審
payload commit `ae94d548d64bf44bc8d0abd8896ee3c0229105fc`，包含依當次 schema 核對的
Desktop 附件、target、來源授權與 history 分頁指引。Catalog 能力描述使其身分
與先前 `0.41.0` 來源不同；前 20 筆映射完整保留，Core、受管檔案集合與
executable bits 不變。

This point-in-time mapping binds the reviewed adapter payload above. Preserve
all twenty prior mappings and the existing fail-closed source checks. A
same-version change in catalog identity still requires all managed groups in
either direction. The installer receipt records the actual selected source
HEAD, which can differ from this mapping's reviewed payload commit when only
non-payload files changed. This record does not prove publication, installation,
live activation or runtime qualification.

## Issue #380: 0.39.0 manual retro mapping / 手動回顧映射

Issue #380 追加第十四筆固定來源映射：source/package `0.39.0` 對應已審 payload commit `9d6c0bdce2f9b4d18f88a97a71110a57796324fa`，加入手動且僅提案的 dev-retro 與 knowledge policy 封裝閉包，保留 #379 需求追溯及 Core v0.5.0 完整 31 檔。新的技能 catalog 與前十三筆依精確 catalog／payload 身分區分，不只按版本字串；前十三筆映射保持不變。

This entry pins the reviewed manual-retro payload above as the fourteenth
mapping. Preserve all thirteen earlier mappings, including the traceability
payload, source/package version 0.39.0, Core v0.5.0 and installer safeguards.
Same-version catalog changes still require all managed groups in either
direction. The mapping does not establish publication, user installation,
live skill activation or qualification for another runtime.


## Issue #379: 0.39.0 traceability mapping / 需求追溯映射

Issue #379 追加第十三筆固定來源映射：source/package `0.39.0` 對應已審 payload commit `b45f044d6bc5d66d8fe7ea422f26c2d2286b740f`，包含輕量需求追溯與未變更的 Core v0.5.0 完整 31 檔。Catalog 的功能描述反映新增需求追溯能力；其 digest 與既有 `0.39.0` payload `c2da9d0b1f029b5816df34a9a5a3e9cadbc3aa70` 不同，兩筆依精確 catalog／payload 身分選取，不只按版本字串。原十二筆映射完整保留。

This point-in-time addition records the reviewed traceability payload at the
commit above without changing source/package version 0.39.0 or Core v0.5.0.
The changed capability description gives this catalog a distinct identity;
preserve the prior twelve mappings, including the earlier 0.39.0 snapshot.
The installer still verifies exact catalog and payload bytes. Crossing catalog
identities retains the existing all-managed-groups boundary even when the version
string matches. Later registry and non-payload documentation commits retain
catalog/payload parity; receipts record the actual selected HEAD. This mapping
proves neither publication nor an update to the user's installation. Historical
sections below remain unchanged.

## 0.38.1 mapping / 固定來源映射

Issue #373 新增第十一筆固定來源映射：source/package `0.38.1` 對應已審 payload commit `c88514225129afc02ccdc3734402042b0e2a5194`，包含 Core v0.4.1 的完整 28 檔。既有十筆映射完整保留。後續 registry 與非 payload 文件提交保持 catalog 及受管 payload 一致；receipt 記錄實際選取的 HEAD。映射不證明已發布或已更新安裝。下方候選段落保留為 mapping 建立前的準備紀錄。

Add the eleventh immutable source mapping for 0.38.1 at the reviewed payload
commit above, including the full 28-file Core v0.4.1 snapshot. Preserve all ten
existing records. Later registry and non-payload documentation commits retain
exact catalog/payload parity; receipts record the actual selected HEAD. Mapping
proves neither publication nor installed adoption. The candidate section below
records preparation before this mapping existed.

## 0.38.1 candidate / 候選

Issue #373 準備 Core v0.4.1 的完整 28 檔。既有十筆正式映射保持不變；新來源需先有實際已審 payload commit，再加入第十一筆固定映射。隔離測試的 synthetic snapshot／mapping 只供測試，不能成為正式 pin 或實裝證據。正式 mapping 完成前，不宣稱此候選可安裝。下方既有映射及歷史原文保留。

Prepare the complete 28-file Core v0.4.1 set. Preserve all ten formal registry entries. The real reviewed payload commit must precede a new immutable mapping. Synthetic fixture mappings remain test data; they establish neither formal source authority nor install readiness.

## 0.38.0 mapping / 固定來源映射

Issue #371 新增第十筆固定來源映射：source/package `0.38.0` 對應已審 payload commit `ac3703efa42ad75ecdc52e7e0476dfcde93ac00b`，包含 Core v0.4.0 的 26 檔。既有九筆映射完整保留。後續 registry 與非 payload 文件提交不改 catalog 或受管 payload；receipt 仍記錄實際選取的 HEAD。映射不證明已發布或已更新安裝。下方 0.37.0 與較舊說明記錄其相應來源階段。

Add the tenth immutable source mapping for 0.38.0 at the reviewed payload
commit above, with the 26-file Core v0.4.0 closure. Preserve all nine existing
records. Later registry and non-payload documentation commits retain exact
catalog/payload parity; receipts record the actual selected HEAD. Mapping does
not prove publication or installed adoption. Earlier paragraphs retain their
historical scope. Synthetic verification commits are not formal pins.

## 0.37.0 mapping / 固定來源映射

本候選新增第八筆固定來源映射：source/package `0.37.0` 對應已審 payload commit `6e3301b9ab488924168b24ec35a4beeb9b170c49`。既有七筆及下方原文完整保留；registry／mapping 文件／README 的後續非 payload 提交不改該 catalog 或受管檔案，實際 HEAD 仍由 receipt 記錄。映射不代表 consumer 已發布或已更新安裝。

Add the eighth immutable source mapping for 0.37.0 at the reviewed payload commit above. Preserve the prior seven records. Subsequent registry and non-payload documentation changes retain exact catalog/payload parity; receipts record the actual selected HEAD. Mapping is not publication or installed adoption.

本來源準備 v0.37.0，採正式 Core v0.3.0 `7efe4eea59031ed5f9ff9c4a8aef5b8f7d2be02e` 與 tag object `0e91dfaa7f3969c9ec3d9647a765ec2f116057bb` 的二十三檔；詳見 [v0.37.0 準備紀錄](releases/v0.37.0-split.md)。既有二十檔與較舊來源段落保留為各階段歷史，固定候選／分數不改。This v0.37.0 source prepares the published 23-file Core v0.3.0 adoption; preserve earlier records and historical evaluations. Consumer publication and installation remain separate.



## 0.36.0 mapping / 固定來源映射

本候選以不可變 payload commit 建立下列完整七筆映射；下方原表保留為原階段歷史。Registry 不自引用其提交，catalog/payload必須與固定來源逐項相符；映射不證明已發布或已更新安裝。The seven reviewed payload identities below are immutable input data, not mutable publication pointers. Existing historical tables retain their original words.

| Source version | Reviewed payload commit |
| --- | --- |
| 0.33.1 | `6b5b0d0bf4e61119a5a87761fc4a6c4d35002e1c` |
| 0.34.0 | `43c650e1196a3a702e2240bd79dd24539fa893a7` |
| 0.34.0 | `f18b202595aea27c9d872c480d2e1b067340b163` |
| 0.35.0 | `e23e18ed0512ece04ca6b6dceba3a6a1cf59b9fd` |
| 0.35.1 | `6cd58e3a776ef705a9cee17ba7e24c6b21181395` |
| 0.35.2 | `73cee30f5aee09c9218505624f1caa433ef72946` |
| 0.36.0 | `ec54012c74a4ab3eb42d5f2152e36138ce9e7c35` |


2026-11-01 source adoption: Core v0.2.0 is fixed at commit `6887bfe6183465e9a9e6ccb4ccd7305a58b37302`, tag object `0ba0fd98e2343f72e555d9bf0e8b1bc5650cd93d`, with twenty files. 本版 source/package0.36.0保留v0.1.1十四檔及先前十一/十三檔的明確 installer history；下方舊 pin/清冊說明保留為相應版本歷史。正式來源、版本與遷移驗證見 [0.36.0 準備紀錄](releases/v0.36.0-split.md)。Source preparation does not update installed skills or prove runtime qualification.

## 繁體中文

此 installer 使用目前程式碼，從明確選定的本機 Git checkout 讀取套件資料。
它不下載來源、不執行所選舊來源的 installer、validator、hooks 或 filters。
執行 installer 的程式根與 `--source` 的 payload 根可以不同。
需要 Bash、Git 與 Python 3 標準函式庫；installer 的完整性檢查不新增 PyYAML 相依。
技能本身的既有 runtime 相依仍適用。

### 技能來源核對

受管技能交易在規劃、取得鎖後、套用前、寫入後及核對收據時，使用同一個
Codex profile 的 `codex plugin list --json` 核對 `installed` 陣列。
空清單可繼續。非空清單限預設 Codex 家目錄及已核對的本機佈局
（CLI 0.179.0 的 openai-curated、openai-bundled、openai-primary-runtime）。
依 CLI 的外掛識別、來源及快取版本定位，不將描述檔版本字串當成快取目錄名稱。
包含停用項目，兩側描述檔須一致。只接受未宣告且沒有技能目錄，或明列
`./skills/` 且目錄存在。逐一檢查兩側的 `skills/<目錄>/SKILL.md`。
快取可以是來源的子集（含已確認的空目錄），同路徑內容須相同。
來源獨有項目也要查。比對目錄名、宣告名稱與所有已審清冊的受管技能名稱，忽略大小寫。
本套外掛、別名、未知格式、權限不安全、清單矛盾、同名或交易中外掛身分與技能快照改變都會停止。
限 256 個外掛、清單 8 MiB、兩側合計 16384 次項目核對、16 層及 32 MiB 描述檔與技能檔。
安裝器不執行外掛程式，也不檢查非選用的其他版本。若交易失敗，只依既有身分核對回復受管檔案與收據。
此處不放寬受控 `decide` 的空外掛要求。Desktop 單獨使用者若無相容 CLI，檔案安裝路徑也會受阻。
無須安裝 Antigravity。只移除代理設定檔且未移除技能時，無須外掛清單。
`status` 只比對標準根的直接目錄名稱，無法證明唯一性。

安裝器依收據及新舊清冊核對目標、家目錄的 `.agents/skills` 和 `.codex/skills`、
指定的 `$CODEX_HOME/skills`。從目前工作目錄及自訂目標另查適用父目錄的 `.agents/skills`，
到首個 Git 根、家目錄或檔案系統根為止。套用前及寫入後再查磁碟。
即使目錄名不同，其他 `SKILL.md` 宣告同名也會阻擋移除，避免舊版重新生效。
名稱須為單行。`description` 可用明確空格縮排的 `>` 或 `|`（可附 `+` 或 `-`），
或單行 JSON 相容的雙引號字串。其餘欄位只接受有限語法。無法識別的格式、下列範圍外的連結或超過 4096 個目錄
都會阻擋。請保留原件及收據，逐項核對衝突路徑和版本，另經授權處理後再試。

只有檔案安裝器可保留實體 `~/.agents/skills` 下最多 64 個直屬別名（根目錄最多 10000 項），例如
`alias-tool -> unrelated-tool`。連結文字只能是同層實體目錄的精確名稱，兩個名稱
都須符合 `[a-z0-9][a-z0-9_-]{0,63}`，不得與任何已審清冊的受管名稱重疊。
每個目標只允許一個別名，且只能含一份單一連結的普通 `SKILL.md`，宣告名稱與目錄相同。
從家目錄到檔案都須由本人持有，實體目錄與檔案不得開放群組或其他使用者寫入。
安裝器從實體路徑讀取，於規劃、鎖定、套用前、寫入後及收據核對時比較別名、檔案身分及內容。
變動即停止，已套用的受管項目依交易規則回復。別名和目標不納入收據，不改動也不執行。
這不保證兩次檢查間無變動，也不認證第三方技能的路由。受控 `decide` 仍拒絕這類連結。

檢查範圍不含其他工作區、管理員來源或介面快取。安裝器無法鎖定外部寫入者。
在新工作階段分別核對探索、顯示、實際載入和執行，證據不全時暫停相依放行。

### 支援來源與版本

受審資料清單接受以下固定 catalog 與完整 payload，包括檔名、內容與 executable bits：

| Source/package version | 已核對來源 commit | 內含 Core |
| --- | --- | --- |
| 0.33.1 | `6b5b0d0bf4e61119a5a87761fc4a6c4d35002e1c` | 無 |
| 0.34.0 開發基線 | `43c650e1196a3a702e2240bd79dd24539fa893a7` | `64b19bb5658432c42cd6a26aa357fd6b1d0fd857` |
| 0.34.0 split | `f18b202595aea27c9d872c480d2e1b067340b163` | `174df2af8dedf813b9bd4e3c184a627ee87d3cd8` |
| 0.35.0 | `e23e18ed0512ece04ca6b6dceba3a6a1cf59b9fd` | `174df2af8dedf813b9bd4e3c184a627ee87d3cd8` |
| 0.35.1 | `6cd58e3a776ef705a9cee17ba7e24c6b21181395` | `7b66978a76597d09be1b55ad199a969b4ee59c0f` |

`installer/source-catalogs.json` 是受審資料清單，並非通用歷史版本解析器。
未知 catalog 或不同 payload 會停止。後續固定 commit 若只有 installer／非 payload
文件改動，而 catalog、完整 payload 與清單一致，可以使用；receipt 記錄實際 HEAD。
可安裝 payload 或 catalog 有未提交修改、未追蹤額外檔、缺檔或 mode 差異時會停止。
Partial/promisor clones 不支援。Repository origin 字串與 digest 是來源／完整性檢查，
不是發行者簽章或 GitHub Tag／Release 已發布的證明。表列版本只表示來源／套件版本。

新安裝選一個群組，相依群組自動加入。以下是需操作人員另行授權的安裝範例，
不是閱讀本文件就執行的命令：

```sh
./install.sh install codex-review-workflow --source /trusted/fixed-checkout
./install.sh update --all --source /trusted/other-supported-checkout
```

跨固定 catalog 更新／降版必須明確選取所有既有管理群組（即使同為 0.34.0）；否則停止並提示使用 `--all`。
`--all` 不新加入 opt-in agent profiles，但會保留並更新先前已明確安裝的 profiles。
同版新增群組可保留其他管理群組，重跑同版 install／update 不認領額外檔案。
移除全部受管內容時，若已裝 profiles，先明選 `uninstall codex-agent-profiles --yes`，
再選 `uninstall --all --yes`。Uninstall 的 `--all` 不選 profiles；尚有相依就拒絕移除。
要降版，仍執行目前受審 installer，再用 `--source` 選舊 payload；不要執行舊 installer。
Core 隨套件固定攜帶，無獨立 installer。選無 Core 的舊版時，交易會退休新版 Core 檔。
Core 交易將完整受管目錄作為單一 rename／rollback 單位，receipt 仍逐檔驗證；
Core 退休時其完整 root 不殘留。其他非管理空父目錄可以保留。
普通 loader 僅接受正式 Core v0.1.1／14 檔；只有目前 installer 明選受審歷史 13／11 檔 descriptor，
仍逐項驗 metadata／bytes／mode／digest，不以任意 lock 或舊 validator 取代。

### 管理權與失敗邊界

新增的 `managed-<canonical-roots-digest>.json` 綁定技能、templates、profiles 根目錄、
群組、實際固定 source revision/version/Core，以及每檔 SHA-256／executable bit。
`installed.jsonl` 保留相容操作歷史，不能單獨證明管理權。舊 receipt 沒有 target-root
binding，因此本版不自動遷移它；`--previous-source` 會明確停止。
即使檔案同 bytes，也不認領缺少管理證據的 imported／unknown 安裝。
真實舊安裝遷移需另行取得可查證的 target ownership 證據與決策；本候選不完成此事。
Receipt 綁定完整三個根目錄；先選定整組 targets。既有安裝若只切換 profile root，
目前不會從另一組 receipt 自動認領共用 dependencies，會停止。新鮮 custom／project
安裝可使用，但多組根共享 dependencies 的管理尚不支援；不要刪 receipt 來繞過。

更新、降版與 uninstall 先核對全部既有管理檔，再確認 plan 身分未漂移。
自訂 bytes、exec bit、額外檔／空目錄、symlink、hardlink、unsafe owner/mode、缺檔或
不完整 receipt 都會停止。`--force` 保留為相容旗標，不豁免這些條件。
非管理 sibling 不被移動或刪除；碰到 planned destination 時停止。
已啟用／保留的 local model mapping destination 仍受既有 guard 保護。

三種操作重用既有 transaction、lock、反向 rollback 與 receipts 替換。
先驗目標 payload／內含 Core，暫存完整新內容，再 promotion，讀回完整 inventory、
退休檔缺席、Core 及 receipt，才報成功。跨 filesystem rename 不可確立時停止。
普通失敗嘗試回復本次 originals；回復失敗報非零與 `CRITICAL`，保留精確位置。
不要把殘留 receipt 或 history row 當作成功；必須重新核對完整 payload。
完整 commit 後清理／unlock 失敗也以非零與 cleanup pending 回報。

### 暫存與回復

Staging 與本次必要 originals 放在 owner-safe state 的交易目錄：
`${XDG_STATE_HOME:-$HOME/.local/state}/codex-dev-skills/backups/v1/transaction.*`。
Receipt 暫存在同一安全 state namespace。已知標準技能、commands、plugins、bundled
skills、相容技能根，以及明選 custom targets，會做 canonical overlap 與有界直系
symlink entry 檢查。範圍由 `install.sh` 的 protected roots 定義；不保證排除任意手填
runtime search paths，也不做全機設定掃描。安全 state 不可放在這些探索根內。

交易成功後，只清理本次建立且身分仍吻合的可重建 originals；不強制永久整包備份。
歷史 backups、未知資料及回復失敗原件不會自動清理。可自行保存固定來源供離線重裝；
cache 不是必要條件，也不能保證來源日後一直可得。來源不可取得時，離線重建不可用。

遇到失敗，先保留輸出的 transaction／receipt recovery 位置與現況，再核對哪一步完成。
確認沒有 installer 運作後，才由操作人員針對精確 originals／targets 決定回復。
若回復完成且 inventory 再次吻合，可以用目前 installer 加原固定 `--source` 重裝／降版。
若管理狀態不完整，先人工釐清，不刪 receipt 來繞過保護，不用 `--force` 強蓋。
本流程不保證 SIGKILL／斷電的跨根原子性、敵對 same-UID 隔離，或不同 state namespace
對同 target 的互斥。Lock 只協調使用相同 canonical state 的合作程序。

開發核對使用 repo 的 `./scripts/project-python -B scripts/sync-installer-catalogs.py --check`。
支援新來源需先審其不可變來源與完整 inventory，再更新產生器的固定 revisions。
不要只改版本字串。此文件採 STE100 原則；未驗證完整標準符合性。

## English

The current installer reads package data from a selected complete local Git checkout.
Its program root stays separate from the `--source` payload root. It does not download
sources or execute the selected source's old installer, validator, hooks or filters.
It requires Bash, Git and Python 3 stdlib. Integrity checks add no PyYAML dependency;
existing skill runtime dependencies still apply.

### Skill source checks

Managed skill transactions check the same Codex profile during planning,
under lock, before apply, after writing and at receipt verification.
An empty `installed` array from `codex plugin list --json` passes. For a nonempty list,
only the default Codex home and verified local layouts are supported
(openai-curated, openai-bundled and openai-primary-runtime on CLI 0.179.0).
Bind each plugin, even if disabled, to its CLI identity, source and selected cache key.
The key may differ from the manifest version. Both manifests must match. Require
either no skill declaration and no skill root or an explicit `./skills/` with a directory.
Inspect every `skills/<folder>/SKILL.md` on both sides, including source-only skills.
The cache can be a subset, even a verified empty directory. Common files must match.
Compare folders and declarations case-insensitively against all reviewed catalog skill names.
Reject this package's plugin, aliases, unsafe permissions, collisions, inconsistent or
unknown inventory, changed plugin or skill snapshots, or a missing CLI (including Desktop-only setups).
Limits are 256 plugins, an 8 MiB listing, 16,384 entry checks, depth 16 and 32 MiB
of manifests and skill files across both trees. The installer does not run plugin code
or inspect unselected versions. Only managed files and receipts qualify for identity-checked
rollback. Controlled `decide` still requires an empty installed list. Antigravity is optional.
Profile-only removal that keeps all skills needs no plugin list.
`status` checks direct standard folder names only.

The receipt and both inventories determine which names to protect. Checks cover
the target, both home roots (`.agents/skills` and `.codex/skills`) and configured
`$CODEX_HOME/skills`. Checks include `.agents/skills` from the current directory and custom target
through the first Git, home or filesystem root. Disk checks repeat before apply
and after writing. A second declaration even under a different folder blocks
removal to prevent an older skill resurfacing. Keep names on one line. A `description` may use
space-indented `>` or `|` blocks with optional `+` or `-`, or a single-line JSON-compatible
double-quoted string. Other fields retain restricted syntax. Unknown formats, links outside the exception below or more than 4096
directories block changes. Preserve originals and receipts. Inspect conflicting
paths and versions and obtain authorization before remediation.

Only the filesystem installer tolerates up to 64 direct aliases in the physical
`~/.agents/skills` directory (at most 10000 root entries). The raw link must name a physical sibling exactly.
Each name must match `[a-z0-9][a-z0-9_-]{0,63}` and avoid every reviewed catalog's
managed names. Allow one alias per target. The target must contain only a regular,
single-link `SKILL.md` declaring its exact directory name. Require user ownership
from home through file and reject group or other writes on directories and files.
Read the physical sibling directly. Compare the mapping, identities and contents
at planning, locked planning, before apply, after apply and at receipt verification.
Stop on drift and roll back managed changes under the transaction rules. Do not
adopt, change or run the alias or its target. This cannot detect all changes between
checks or certify third-party routing. Controlled `decide` still rejects these links.

Other workspaces, administrator sources and UI caches remain outside this check.
External writers can still race it. Verify discovery, display, loading and execution
separately in fresh sessions before dependent delivery.

### Supported sources and versions

The table above identifies five fixed catalogs/payloads: 0.33.1, distinct
development and formal-Core split snapshots with the same 0.34.0 version, 0.35.0,
and 0.35.1.
The data allowlist binds the full file set, bytes and executable bits.
Unknown catalogs or payloads stop.
A later fixed HEAD with only installer or other non-payload changes is supported when
its catalog and complete payload still match. The receipt records that actual HEAD.
Dirty payloads, extra untracked skill files, missing files and mode drift stop.
Partial/promisor clones are unsupported. Origin text and digests do not authenticate
a publisher or prove GitHub Tag/Release publication. The listed versions describe
source/package versions only.

Use the current installer with `--source /trusted/fixed-checkout` to select a supported
version. The examples above require a separate operator decision before execution.
Cross-catalog update or downgrade, including the same version, must explicitly select all managed groups, or stop.
`--all` adds the normal groups. It does not newly opt into agent profiles, but updates
profiles that were already installed deliberately. Same-version group additions preserve
other groups. Repeated install/update does not adopt unknown identical files. For a
downgrade, run the current installer against old payload data. To remove all managed
content when profiles are installed, explicitly select `uninstall codex-agent-profiles --yes`
before `uninstall --all --yes`. Uninstall's `--all` excludes profiles and refuses to remove
their remaining dependencies. Core travels inside the
package; it has no separate installer. Downgrade to 0.33.1 retires the new Core files;
The transaction moves the complete managed Core root as one directory unit,
while receipts remain per-file; retired Core leaves no Core root. Other unmanaged
empty parents can remain. Ordinary loading accepts only the formal Core v0.1.1 fourteen-file pin. Only
the current installer explicitly selects fixed reviewed thirteen/eleven-file historical descriptors,
with full metadata/byte/mode/digest checks and no old validator execution.

The small `managed-<canonical-roots-digest>.json` receipt binds canonical target roots,
groups, actual source revision/version/Core and per-file hashes/executable bits. The
legacy `installed.jsonl` is history, not sufficient ownership evidence. Its old rows lack
target-root binding. This version refuses automatic legacy migration, including requests
with `--previous-source`. A matching source does not establish ownership of imported
files. A real legacy migration needs separately verified ownership evidence and a
decision; this candidate does not complete it.
Receipts bind all three target roots. Select that tuple before installation. Switching
only the profile root does not adopt dependencies owned under another tuple and stops.
Fresh custom/project installs work; sharing dependencies across root tuples is unsupported.
Do not delete a receipt to bypass this boundary.

Update, downgrade and uninstall verify all managed content before mutation and retain
the verified identities through apply. Custom bytes, modes, extra files/empty directories,
links, unsafe ownership/permissions, missing files or incomplete receipts stop. `--force`
does not waive these checks. Unmanaged siblings stay in place; occupied new destinations
stop. Existing local model mapping destination reservations remain protected.

The existing transaction engine stages new content, retains originals until payload/Core
and receipt readback pass, and rolls back failures. New and retired files participate in
the same transaction. A cross-filesystem rename stops. A failed restore returns nonzero,
reports `CRITICAL` and preserves exact recovery locations. A receipt/history row alone
is not a success proof: verify the full payload again. Cleanup or unlock failure after
commit returns nonzero and reports pending work.

Staging/originals use owner-safe state `backups/v1/transaction.*`; receipts stage in the
same safe state namespace. Canonical overlap and bounded direct symlink-entry checks
cover known standard skill/command/plugin/bundled/compatibility roots and selected
custom targets. `install.sh` defines that set. This does not cover arbitrary manually
configured search paths or scan all machine settings. Keep state outside discovery.

After success, cleanup removes only this transaction's verified reconstructible originals.
It does not require a permanent whole-package backup, delete historical backups or
remove unknown/recovery-failed data. You may retain a fixed source for offline recovery;
a cache is optional. Future source availability is not guaranteed. Without that source,
offline reconstruction is unavailable.

After failure, preserve the reported recovery paths and inspect completed steps. Confirm
no installer is active before an operator chooses exact original/target moves. Once the
original inventory is restored, use the current installer with its fixed `--source` to
reinstall/downgrade. Incomplete management state needs investigation; deleting a receipt
or adding `--force` is not a recovery procedure. There is no cross-root atomicity guarantee
for SIGKILL/power loss, hostile same-UID isolation, or lock coordination across different
state namespaces targeting one destination. The lock coordinates cooperating processes
with the same canonical state only.

Developers check generated data with the pinned repository resolver and the `--check`
command above. Review each new immutable source and inventory before adding a supported
revision; changing a version label is insufficient. This text follows STE100 principles;
full standard conformity is unverified.
