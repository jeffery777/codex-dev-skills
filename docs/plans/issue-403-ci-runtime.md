# Issue #403 — CI 執行環境與事件政策恢復

追蹤：[Issue #403](https://github.com/jeffery777/codex-dev-skills/issues/403)。
本計畫供本 repository 的維護者使用，不是執行收據或平台變更授權。

## 目標與需求

修復固定 Python 3.12.9 與 runner 的相容性，釐清受信任 workflow 的事件阻擋，
並保留既有 CI、receipt、專用 App 與完整審查要求。

| 需求 | 候選與保留條件 | 驗證 |
| --- | --- | --- |
| CI 安裝固定 Python | validation 與 controller 固定 `ubuntu-24.04`；Python pin、actions SHA、權限、checkout、事件與失敗判定保持原契約 | runner／workflow 測試，乾淨 hosted runner 實跑 |
| 固定 workflow 身分 | 配對候選 workflow 與 sole-new blob pin；候選 pin 不得自行授權 old/new 過渡 | policy parser、配對拒絕測試、獨立審查 |
| 可重用的 bridge 驗證 | 保留歷史 #388 fixture，當前 bridge 依自身實際 PR 與 blob 身分驗證；拒絕錯 PR、未知、反向及 new/new 配對 | control-plane 測試與本次 rollout 的平台讀回 |
| 安全恢復與文件一致 | 一般升級走 bounded transition；既有 CI 已故障時另核定維護恢復，不無條件停用整個 ruleset | 對照所選 GitHub profile、完整 live ruleset、深入審查及 SDS |

先讀回既有 Issue、從已核對的 main 建立 Issue-ID 遠端分支，再同步本機與
確認 ownership，才開始 tracked edits。原始紀錄保存在忽略的
`.work/verification/403/` 與 `.work/review/403/`，不提交機密或 runtime 狀態。

## 故障分類與證據要求

Repository Validation 在 Ubuntu 26.04 x64 安裝 Python 3.12.9 時失敗，不能
記為 unit tests 失敗或成功。[官方套件清冊](https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json)
列有 Ubuntu 24.04 x64 套件；這不代替本專案 hosted 執行證據。

兩份 `pull_request_target` workflow 的啟動失敗另由 GitHub UI annotations
與[官方預設事件政策](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target#default-policy-for-pull_request_target)
查證。顯式 policies 清單為空不代表隱含預設保護不存在。事件啟動、Python
安裝、內容審查及專用 App readiness 各自讀回，不以一項成功關閉其他缺口。

## Actions 政策與 runner 維護的邊界

兩份受信任 workflow 所需的精確事件範圍如下；Actions 政策的核定與執行證據
依既有 artifact 規則保存，不能用本計畫宣稱平台狀態持續有效。

| Workflow 路徑 | 核對的事件範圍 |
| --- | --- |
| `.github/workflows/pr-issue-link.yml` | `pull_request_target` |
| `.github/workflows/exact-head-merge-readiness.yml` | `pull_request_target`、`issue_comment`、`workflow_run`、`workflow_dispatch` |

runner 維護不擴大這些事件或 workflow 範圍，也不變更 secret／token 權限。
開窗前讀回當前政策與 `exact-head-merge-gate` environment 的 default-branch
限制。不得從任意 ref 派送持有 App 憑證的 workflow。

## 維護例外候選與停止點

健康 CI 下仍依[既有 bounded transition](../../policies/github-exact-head-enforcement-profile.md#bounded-workflow-transition)
走兩 PR 流程。本次舊 validation 與受信任 default-branch controller 自己無法
安裝固定 Python，正常 bridge 的前置不能假定成立。

本次改提單一 maintenance PR，須由使用者明確核定一次性偏離正常兩 PR 流程。
先完成候選的必要測試、獨立深入審查及 SDS 適用性驗證，再建立實際 PR，
取得其當前 head 真正的 hosted `Validate repository` 與非 draft Issue Link
成功，以及完整 base-to-head Merge Review。CI 未成功時不開窗，也不進一步
移除 Validation 檢查。

實際 ruleset 調整與 merge 前，另綁定 repository、PR、base/head/merge-base、
diff identity、精確 payload、操作者、窗口及可用的復原方式，交由使用者確認。
唯一提議暫移項為專用 App 的 `Exact-Head Merge Readiness`；保留 Validation、
Issue linkage、strict checks、PR、review-thread、刪除與 force-push 保護，
保持 enforcement active、bypass actors 為空。須依 live conditions 揭露所有
受影響 ref，確認無其他 auto-merge、queue 或並行合併；無法確保就不開窗。

對核准 exact head 正常 merge 後，立即恢復完整原 ruleset 並讀回，不等待
canary 成功才關窗。例外只記為維護授權，不記為 App gate PASS 或成功 receipt。
在完整保護恢復後，才用包含新 main 的 open PR/head 驗證真正 hosted CI、
controller、receipt 及專用 App。#402 的舊 head 或已合併維護 PR 都不能替代
這個 canary；#402 更新、重審與合併保留各自的明確授權。

若 merge 結果不明，先恢復保護並讀回，再查 PR/main，不盲目重送。恢復失敗
就停止其他交付，依事先核定的跨裝置人工方式還原；不宣稱自動復原保證。
Canary 失敗時維持完整保護並診斷。若確須 source rollback，另審 forward revert
及配對 workflow pin／反向過渡或維護方案，不反用 forward bridge，不 force
push 或 reset main。恢復 GitHub ruleset 不得誤作單獨恢復舊 source pin。

## 完成條件與範圍

乾淨 hosted runner 須以正確 Python／PyYAML 通過 repository checks、所有
test shards 與 aggregate；兩份事件 workflow 正常啟動，receipt 與專用 App
check 綁定當前 head，並完成完整 base-to-head Review 及必要 SDS。修復後
重新驗證 #402；若它的 head 改變，重做完整 Merge Review。

本次不修改共享 Core、可安裝技能、CLI executor、installer 或發行版本。
是否準備 `v0.41.1` 另依完整候選範圍與 release gate 評估。本機／mock 測試
不證明 hosted 行為，本文亦不宣稱完整 ASD-STE100 符合性。
