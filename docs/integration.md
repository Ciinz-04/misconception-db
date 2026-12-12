# 整合介面（W03，契約 v0.1.0）

本文件說明本模組對外的資料契約與錯誤規則介面。契約定義在 `schemas/*.schema.json`，由 `scripts/w03/gen_schemas.py` 產生；程式端用 `engine/contracts.py` 檢查。

## 1. 六種資料契約

| 契約 | 誰產生 | 誰使用 | 用途 |
|---|---|---|---|
| `misconception` | 本研究（目錄） | 規則引擎、出題 | 一條錯誤規則的描述、來源、類型、觸發條件、反例、支援階段 |
| `mc_instance` | 本研究 | 規則引擎 | 規則在某個 KU 的哪一步出現 |
| `item_template` | 本研究／第三位 | 出題、選題 | 題目參數、限制、正解程式、各規則的錯答預測 |
| `attempt` | B0／第一位（經 adapter 轉換） | 品質檢查、規則引擎 | 一次作答：逐行算式、品質、提交狀態、是否看過提示或答案 |
| `diagnosis_event` | 本研究 | 選題、第二位（記憶回寫） | 證據狀態、候選規則、匹配、反證、原因碼 |
| `practice_plan` | 本研究 | B0 | 兩題練習：模式、每題來源、回退原因、截止時間 |

共同規則：

- 所有 ID 都不能是空字串。
- 時間一律帶時區（`Z` 或 `+08:00`）。
- 欄位不能多也不能少（`additionalProperties: false`）。
- 版本欄位使用 `x.y.z`；KU 版本只接受已取得的版本，目前只有 `ku_v2`。

## 2. 幾個關鍵約定

**KU 不明不造 ID。** `diagnosis_event.ku_id` 可以是 `null`，此時 `evidence_status` 只能是 `INSUFFICIENT` 或 `UNRESOLVED`，`ku_version` 也必須是 `null`。

**缺資料不能冒充空白。** `attempt.submission_status` 分五種：

| 狀態 | 意思 | `raw_lines` |
|---|---|---|
| `submitted` | 有作答 | 至少一行，且要有 `quality` |
| `blank` | 交卷但空白 | `[]` |
| `skipped` | 使用者跳過 | `null` |
| `missing` | 資料遺失或沒傳到 | `null` |
| `unsubmitted` | 還沒交卷 | `null` |

**一次匹配不等於確認迷思。** `CANDIDATE` 表示一次可靠的可重現匹配，`SUPPORTED` 需要跨題證據，兩者都必須有 `candidate_ids` 與 `matches`。`INSUFFICIENT`、`UNRESOLVED`、`NO_ERROR_OBSERVED` 不得列候選。`probability` 只有校準後才能填，未校準的分數放 `score`。

**兩題固定。** `practice_plan.budget` 固定為 2，並依有效針對題數量決定模式：

| 有效針對題 | 模式 | 題目 | `fallback_reason` |
|---|---|---|---|
| 2 | `TARGETED` | 2 題針對題 | `null` |
| 1 | `MIXED` | 1 題針對題＋1 題一般同 KU 題 | `ONE_TARGETED_VALID` |
| 0 | `KU_ONLY` | 2 題一般同 KU 題 | `null`、`NO_TARGETED_VALID` 或 `TIMEOUT` |
| 一般題也沒有 | `FALLBACK_TEACHING` | 不出題，回原教學 | `NO_VALID_PAIR`、`TIMEOUT` 或 `KU_UNKNOWN` |

## 3. 錯誤規則介面（BuggyRule）

W04 起每條可執行規則實作下列介面（`engine/` 內）：

```python
class BuggyRule(Protocol):
    rule_id: str          # 例如 "EQ-07b"；正式登錄後對應 MC-ALG-003
    version: str          # x.y.z，與 misconception.version 一致

    def triggers(self, prev_ast, params, domain) -> bool:
        """這一步是否在規則的適用範圍內（例如括號內有兩項以上、第二項不為 0）。"""

    def step(self, prev_ast, params, domain) -> list[Prediction]:
        """給學生的上一行，預測犯這個錯的人會寫出的下一行（逐步匹配）。"""

    def solve(self, params, domain) -> list[Prediction]:
        """只有最終答案時，預測犯這個錯會得到的答案（final_only，強度低於逐步匹配）。"""
```

`Prediction` 至少包含：數學物件（保留未化簡的 AST）、假設條件、受影響的節點、規則版本、局部說明模板 ID。

規則與 KU 的關係由 `mc_instance` 記錄。`step_id` 可以是 `null`：思考鏈步驟庫還沒完成時，只用 `step_desc`（例如「去括號」）描述錯點，不必等完整步驟庫。

## 4. 版本與相依

| 項目 | 目前版本 | 來源 |
|---|---|---|
| 資料契約 | 0.1.0 | 本研究 |
| KU | ku_v2（165 個） | 第二位，SHA256 見 `data/raw/ku/ku_manifest.json` |
| 目錄 | 120 條（`db/catalog/`） | 本研究 |

## 5. 尚未到位的真實依賴

| 依賴 | 負責 | 狀態 | 目前做法 |
|---|---|---|---|
| 辨識輸出格式（逐行算式、品質欄位） | 第一位 | 未取得 | `attempt` 先依計畫 R03 定義，W09 寫 adapter 對接 |
| KU 版本號、改名與失效對照表 | 第二位 | 待確認 | 以 `ku_v2`＋SHA256 識別 |
| 記憶服務事件格式 | 第二位 | 未取得 | `diagnosis_event` 先依 R03 定義，W11 對接 |
| 出題服務回傳格式 | 第三位 | 未取得 | `item_template` 先依 R03 定義，W10 對接 |
| B0 的 learner、question、attempt、batch、event ID | B0 | 未取得 | 範例使用自編 ID，W09 寫 identity_map.md |
