# W03 凍結最小資料契約

狀態：已完成（契約 v0.1.0 凍結，本機測試全部通過）；KU 改版對照表待第二位

## 完成的工作與證據

| 步驟 | 內容 | 證據 |
|---|---|---|
| 1 | 依 R03 寫六種 JSON Schema：misconception、mc_instance、item_template、attempt、diagnosis_event、practice_plan；列出 enum 與版本欄 | `schemas/*.schema.json`（由 `scripts/w03/gen_schemas.py` 產生） |
| 2 | 使用第二位的 KU v2 小集合當例子；`ku_version` 只接受已取得的 `ku_v2`；一對多對應已在 `db/catalog/ku_mapping.csv` | 範例使用 A-7-1-4、N-7-4-3、A-7-3-1、A-8-3-1 |
| 3 | 每種至少 3 個有效例、3 個無效例（共 21 個有效例、42 個無效例）；attempt 另含 blank、missing、unsubmitted | `tests/contracts/examples/`、`expected.json` |
| 4 | 契約測試：缺 ID、錯 enum、錯版本都得到結構化錯誤（kind、path、validator、message） | `tests/contracts/test_schemas.py`、`engine/contracts.py` |
| 5 | BuggyRule 介面與可空的 step_id 寫進整合文件 | `docs/integration.md` |
| 6 | 契約固定為 v0.1.0；列出尚未到位的真實依賴 | `docs/integration.md` 第 4、5 節 |
| 加做 | 會考誘答紀錄轉 CSV，選答百分比標 `aggregate_only`（W02 遺留） | `sources/cap_exam/cap_distractors_111-115_linear_eq.csv` |

契約內建的規則（舉例）：

- KU 不明時 `ku_id` 為 null，只能是 INSUFFICIENT 或 UNRESOLVED，不自創 ID。
- 缺資料不能冒充空白：`blank` 的 raw_lines 是 `[]`，`missing`、`unsubmitted`、`skipped` 必須是 `null`。
- 時間必須帶時區；ID 不能是空字串。
- T2 必須寫舊規則；只有 T1、T2、T6、T8 能標為 executable 或 validated，且至少要有一個反例。
- 練習固定 2 題，模式與回退原因必須一致。

## 測試

本地測試：本機 `uv run pytest tests -q` 83 passed（smoke 4 項＋契約 79 項），見 `test_log.txt`。模擬整合：無。真實整合：無。

## 工時

實際：約 2 小時（事後估計）；累計：67 小時（舊週報 57 小時＋新計畫 W01–W03 10 小時）／本人排程 567 小時

## 各支援階段數量

與 W02 相同：候選 121、目錄候選 120、已審核描述 0、可執行 0、已驗證 0。

## 未完成、依賴與下一步

- 第二位確認 KU 版本號與改名、失效對照表。
- P2.2（11/26）的三個 Schema 已依 R03 改寫欄位名稱，`examples/` 三個舊範例同步換成新版。
- 下一步 W04：三條代表規則（負號只改第一項、分配律只乘第一項、移項未變號）。
