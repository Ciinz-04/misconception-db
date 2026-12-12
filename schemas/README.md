# 資料契約（R03，v0.1.0）

六種契約的 JSON Schema（draft 2020-12）。不要直接手改 JSON，改 `scripts/w03/gen_schemas.py` 後重新產生：

```bash
uv run python scripts/w03/gen_schemas.py schemas
uv run python scripts/w03/gen_examples.py tests/contracts/examples
uv run pytest tests/contracts -q
```

| 檔案 | 內容 |
|---|---|
| `misconception.schema.json` | 全域迷思（錯誤規則描述） |
| `mc_instance.schema.json` | 迷思在某個 KU 的實例 |
| `item_template.schema.json` | 題目範本 |
| `attempt.schema.json` | 一次作答事件 |
| `diagnosis_event.schema.json` | 診斷事件 |
| `practice_plan.schema.json` | 兩題練習計畫 |

有效例與無效例在 `tests/contracts/examples/<契約>/`，無效例預期違反的規則寫在 `expected.json`。欄位說明與約定見 `docs/integration.md`。

P2.2（11/26）版本的三個 Schema 欄位名稱已依新計畫 R03 改寫（例如 `mc_id` → `rule_id`），舊版留在 git 歷史中。
