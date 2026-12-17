# W01 保留環境並建立可重現工作區

狀態：環境項已完成；原 App 必要操作待在 App 上確認

## 完成的工作與證據

| 步驟 | 內容 | 證據 |
|---|---|---|
| 1 | 沿用既有 repo、看板、LLM API、Langfuse，不重建 | 既有 commit 與 `pyproject.toml` |
| 2 | 依 R01 建立缺少的目錄；`pyproject.toml` 加入 pydantic、hypothesis | 新目錄的 `.gitkeep` |
| 3 | smoke test：匯入套件、解析 x+x 並驗證等於 2x | `tests/unit/test_smoke.py` |
| 4 | 第二個乾淨環境以 requirements.lock.txt 重跑，結果一致 | `docs/environment.md`、`requirements.lock.txt` |
| 5 | 原 App 必要操作清單 | `docs/scope.md` 第 3 節（位置與點擊數待確認） |
| 6 | 四人分工與對第二位的 KU 需求 | `docs/scope.md` 第 2、4 節 |

## 測試

本地測試：兩個環境各 4 passed（0.36 s、3.34 s），見 `test_log.txt`。模擬整合：無。真實整合：無。

## 工時

實際：約 3 小時（事後估計）；累計：60 小時（舊週報 57 小時＋新計畫 W01–W01 3 小時）／本人排程 567 小時

## 各支援階段數量

不適用（W02 起統計）。

## 未完成、依賴與下一步

- 原 App 必要操作要在 App 上逐項確認（依賴 B0）。
