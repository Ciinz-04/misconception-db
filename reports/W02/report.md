# W02 核對候選與來源

狀態：已完成（P2.1 試分類 20 條保留老師覆核欄，狀態為待老師檢查）

## 完成的工作與證據

| 步驟 | 內容 | 證據 |
|---|---|---|
| 1 | 30 篇論文與 5 題會考建成來源表；12/15 補齊 TH02、TH06、TH13、TH15、TH19 的作者、年份、題名 | `db/catalog/sources.csv`（35 筆，全部 `ok`；NDLTD 連結 3 篇，其餘待補） |
| 2 | 121 條候選原文完整匯入，保留舊 ID 與原分類 | `db/catalog/candidates.csv` |
| 3 | 121 與目錄的差異帳：11/19 拆分 10 條、合併 12 條、需補資料 1 條（121 → 118）；12/13 審 KU 時再拆 PM-06、PM-07（118 → 120） | `db/catalog/reconciliation.csv` |
| 4 | P2.1 試分類 20 條的分類理由（第 0 步、第 2 步判斷過程）與老師覆核欄（待老師檢查） | `db/catalog/trial_classification_20.csv` |
| 5 | 會考題與選答百分比分開存，標註不是個人診斷標準 | 會考誘答紀錄保留在 `sources/exam_notes/`；`sources.csv` 只記題號 |
| 6 | 19 個有條目單元與 10 個無條目單元 | `db/catalog/unit_coverage.csv` |
| 加做 | KU v2 匯入（165 個）並記 SHA256 | `data/raw/ku/ku_manifest.json`、`data/derived/ku_index.csv` |
| 加做 | 120 條目錄對應到 KU v2，研究生已逐條審定：110 條對上（166 列，primary 110、secondary 46），10 條對不上（9 條國小先備、SM-01 視覺判斷） | `db/catalog/ku_mapping.csv`（全部 `reviewed`）；審定過程見 `scripts/w02/apply_review_20261213*.py` |

## 測試

本地測試：計數核對在產生與審定腳本內以 assert 檢查（121 候選、目錄 120、差異帳淨 −1、KU 165、ku_id 都存在、每條對上的迷思剛好一個 primary、全部 reviewed）。模擬整合：無。真實整合：無。

## 工時

實際：約 5 小時（事後估計）；累計：65 小時（舊週報 57 小時＋新計畫 W01–W02 8 小時）／本人排程 567 小時

## 各支援階段數量

| 階段 | 數量 |
|---|---|
| 候選（candidates） | 121 |
| 目錄候選（catalog_candidate） | 120 |
| 已審核描述（reviewed_description） | 0 |
| 可執行（executable） | 0 |
| 已驗證（validated） | 0 |

## 未完成、依賴與下一步

- 會考誘答紀錄已於 W03 轉成 `sources/cap_exam/cap_distractors_111-115_linear_eq.csv`。
- 論文 NDLTD 永久網址（選填）。
- 下一步 W03：六種 Schema 與契約測試。
