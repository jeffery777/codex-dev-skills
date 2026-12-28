# Antigravity 明示終端套件

本候選只提供共用核心的唯讀 decide、治理輸入範本和授權。它不註冊技能、啟動模型或執行建議。全域、外掛及被遮蔽的來源尚不能完整核對，原生註冊與自動選取仍停止。不要把套件、工具或復原目錄放進平台探索位置，也不要用 App 開啟這些目錄。

## 信任與使用範圍

限已確認沒有並行操作的 macOS 私有本機目錄。停止相關使用，確認沒有其他寫入者、共享 ACL、同步、掛載別名或自訂探索路徑。檢查不到這些條件就停止。路徑用絕對實體路徑，目標使用專用的空白 0700 目錄，路徑各層均不可使用隱藏目錄。內建檢查只涵蓋常見探索標記與一般檔案權限。隔離 Python 選項不能隔離同帳號程序。不要在現用技能目錄操作。

維護者從獨立核准的完整乾淨來源以核准的工具 checkout 執行下列命令。OUT 必須不存在，父目錄為私有目錄。來源與工具都須可信。維護者另行核對輸出的固定提交、清冊和工具摘要，再透過受信任的交付途徑提供。此候選未發行。

```sh
./scripts/project-python -ISB scripts/antigravity-package.py build "$SOURCE" "$REVISION" "$OUT"
```

消費端只需受信任的 Python 3.12.9、獨立的 antigravity-package.py 及四個檔案組成的包。工具須在包及安裝目錄外，執行前從獨立來源核對工具本身與各版 manifest.json 的 SHA-256，不能從待驗包自行取得核准值。A、B 為各自的清冊摘要。CASE 是外部核准的 UTF-8 JSON，CASE_PIN 為對應摘要，HISTORY 為獨立確認的歷史摘要，確無歷史才用 none。decision.yaml 可作為欄位參考。遇到拒絕或不確定結果須停止相依操作，保留現場。

```sh
"$PY" -ISB "$TOOL" install "$ROOT" none "$PACKAGE_A" "$A"
"$PY" -ISB "$TOOL" install "$ROOT" "$A" "$PACKAGE_B" "$B"
"$PY" -ISB "$TOOL" decide "$ROOT" "$B" "$CASE" "$CASE_PIN" "$HISTORY"
"$PY" -ISB "$TOOL" install "$ROOT" "$B" "$PACKAGE_A" "$A"
"$PY" -ISB "$TOOL" install "$ROOT" "$A" "$PACKAGE_B" "$B"
"$PY" -ISB "$TOOL" remove "$ROOT" "$B"
```

每次只切換 current。移除會撤下啟用標記，保留所有版本與未受管資料，不清除磁碟。中斷後先核對 current、原始核准值及完整副本，舊標記仍在時沿用舊版，新標記完整時可依上列換版方式復原。確定已移除時可從核准包以 none 重裝。標記或內容異常時保留原件、改用新私有目錄重新驗證。尚未驗證斷電耐久性。輸出只供人員核對，無權核准外部寫入、掃描、治理例外或工作交接。
