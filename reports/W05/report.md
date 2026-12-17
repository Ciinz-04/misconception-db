# W05 實作品質與三態數學驗證

狀態：已完成（辨識端實際格式待 W09 對接）

## 完成的工作與證據

| 步驟 | 內容 | 證據 |
|---|---|---|
| 1 | 提交狀態檢查：blank、skipped、missing、unsubmitted 都回 INSUFFICIENT，且原因碼分開（缺資料不冒充空白） | `engine/quality.py` |
| 2 | 保存 raw_lines、未化簡的 AST（字串）與 parser／check 版本；不使用 eval | `engine/math_check.py`（Analysis） |
| 3 | `compare_step` 只回 VALID／INVALID／UNKNOWN；無法證明一律 UNKNOWN | `engine/math_check.py` |
| 4 | x/x 定義域、方程兩邊乘 x、前綴 UNKNOWN、解析失敗的測試 | `tests/unit/test_quality_math.py` |
| 5 | 第一位辨識品質的本地 fixture：負號、指數、分數範圍、行切割歧義與低信心 → 先重處理，仍有歧義就回退 | 同上 |
| 6 | 回放 8 個案例：UNKNOWN 不被當成學生錯誤，也不做規則歸因 | 同上（test_replay） |

## R05 六種必測輸入

| 輸入 | 結果 |
|---|---|
| x+x → 2x | VALID |
| 3(x+2) → 3x+2 | INVALID，EQ-07a 可重現 |
| x/x → 1（未說 x≠0） | UNKNOWN（DOMAIN_RESTRICTION_UNSTATED）；宣告 x≠0 後 VALID |
| 方程兩邊乘 x | 1/x=2 → 1=2x：VALID；x=2 → x²=2x：UNKNOWN（MULTIPLIED_BY_EXPRESSION）；x²=x → x=1：INVALID（LOST_SOLUTION） |
| 負號／分數範圍辨識有歧義 | 第一次 REPROCESS；重處理後仍歧義 → INSUFFICIENT；不因規則符合而解除歧義 |
| 前面 UNKNOWN，後面 INVALID | ERROR_FOUND，標 UNCERTAIN_PREFIX，只稱「最早可確認錯誤」 |

## 支援範圍與限制

- 支援有理係數的多項式與整數次方的有理式；根號、非整數次方回 UNKNOWN。
- 方程式只處理單一未知數（比較實數解集）；多變數只接受「差一個非零常數倍」，其他回 UNKNOWN。
- 品質門檻（信心 < 0.6 視為歧義）是先導設定，W14 依先導資料重估。
- 辨識端的實際欄位格式尚未取得（第一位），目前用依 R03 定義的 fixture。

## 測試

本地測試：Mac 上 `uv run pytest tests -q` 173 passed（含品質與數學 34 項），見 `test_log.txt`。模擬整合：辨識品質使用本地 fixture（mock_only）。真實整合：無。

## 工時

實際：約 2 小時（事後估計）；累計：73 小時（舊週報 57 小時＋新計畫 W01–W05 16 小時）／本人排程 567 小時

## 各支援階段數量

與 W04 相同：候選 121、目錄候選 117、已審核描述 0、可執行 3、已驗證 0。

## 未完成、依賴與下一步

- 第一位的辨識輸出格式（W09 對接）。
- 下一步 W06：一般同 KU 分支（KU_ONLY，固定兩題）。
