# W04 完成三條代表規則（C1）

狀態：已完成（C1）

## 完成的工作與證據

| 步驟 | 內容 | 證據 |
|---|---|---|
| 1 | 目錄 120 條轉成正式格式（misconception 契約 v0.1.0），四種支援階段分開記錄；來源依拆分、合併規則繼承，並加入會考誘答的 CAP 來源 | `db/catalog/catalog.jsonl`、`scripts/w04/build_catalog.py`；`sources.csv` 補 CAP114_02 |
| 2 | EQ-07b 負號只改第一項：triggers、step、solve，保留未化簡的 AST | `engine/rules/representative.py`（NegFirstOnly） |
| 3 | EQ-07a 分配律只乘第一項：排除 a = 0、a = 1、第二項為 0 | 同上（DistFirstOnly） |
| 4 | EQ-08a 移項未變號：限定 x 係數為 1、一個常數項、右邊不含 x | 同上（MoveNoSign） |
| 5 | 每條 5 個正例、5 個不觸發例、退化例、等價表示、獨立例，加性質測試 | `tests/unit/test_rules.py` |
| 6 | C1：列出未驗證範圍（見下） | 本報告 |
| 加做 | 保留原式結構的解析器（不用 eval），sympy 只用於等價判斷 | `engine/mathast.py` |
| 加做 | 目錄契約測試：120 條都符合契約、來源都存在、executable 與實作一致 | `tests/contracts/test_catalog.py` |

為什麼自己寫解析器：sympy 的 `parse_expr(evaluate=False)` 仍會把 −(x−2) 改寫成 2−x，括號與符號位置消失，無法比對學生的步驟。

獨立例：114 年會考第 2 題，EQ-07b 由 (5x²−2x)−(4−3x) 算出 5x²−5x−4，等於選項 D（全體 8.46%、待加強 23.94%），且不等於正答 B。

## C1：已支援與未驗證的範圍

| 規則 | 已支援 | 尚未支援（回 UNKNOWN 或不觸發） |
|---|---|---|
| EQ-07b | 最外層和式中「−(兩項以上)」；方程式左右兩邊；係數可為分數 | 括號內再有括號；括號前是 −2 等非 −1 的係數（屬分配律）；跨行的多步驟錯誤 |
| EQ-07a | 最外層和式中「常數 × (兩項以上)」，乘數在左或右，可為負數或分數 | 乘數含變數（2x(x+1)）；這一項前面是減號；括號內再有括號 |
| EQ-08a | x + c = d、c + x = d、x − c = d | x 係數不是 1；左邊有兩個以上常數項；x 在右邊；一次移多項 |

這三條規則只通過單元測試與性質測試，屬於 executable，不是 validated：尚未用獨立的真實作答驗證。

## 測試

本地測試：Mac 上 `uv run pytest tests -q` 139 passed（smoke 4、契約 79、目錄 5、規則 51），見 `test_log.txt`。模擬整合：無。真實整合：無。

## 工時

實際：約 4 小時（事後估計）；累計：71 小時（舊週報 57 小時＋新計畫 W01–W04 14 小時）／本人排程 567 小時

## 各支援階段數量

| 階段 | 數量 |
|---|---|
| 候選（candidates） | 121 |
| 目錄候選（catalog_candidate） | 117 |
| 已審核描述（reviewed_description） | 0 |
| 可執行（executable） | 3（EQ-07b、EQ-07a、EQ-08a） |
| 已驗證（validated） | 0 |

## 未完成、依賴與下一步

- 下一步 W05：品質檢查與三態數學驗證（VALID／INVALID／UNKNOWN）。
