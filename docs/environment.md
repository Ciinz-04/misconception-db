# 開發環境紀錄（W01）

沿用既有 repo 的 uv 環境（`pyproject.toml`、`uv.lock`），不重建。金鑰放 `.env`，不進 repo。

## 1. 機器與版本

| 項目 | 內容 |
|---|---|
| OS | macOS 27.0 |
| CPU／RAM | Apple M1 8GB |
| Python | 3.12.15 |
| sympy | 1.14.0 |
| pydantic | 2.50.1 |
| pytest | 9.1.1 |
| hypothesis | 6.173.2 |
| repo commit | e328db2 |

## 2. 第一個環境（專案環境）

```bash
cd ~/Documents/study/Lab/Project/misconception-db
uv lock                      # pyproject 新增 pydantic、hypothesis 後重新鎖定
uv sync
uv export --no-hashes --format requirements-txt -o requirements.lock.txt
uv run python -c "import sys,sympy,pydantic; print(sys.version); print(sympy.__version__, pydantic.VERSION)"
uv run pytest tests/unit/test_smoke.py -q
```

結果：4 passed in 0.36s

## 3. 第二個乾淨環境（只用 requirements.lock.txt）

```bash
uv venv /tmp/clean-env --python 3.12
uv pip install --python /tmp/clean-env/bin/python -r requirements.lock.txt
/tmp/clean-env/bin/python -m pytest tests/unit/test_smoke.py -q
```

結果：4 passed in 3.34s

## 4. 兩個環境的差異與修正

| 差異 | 修正 |
|---|---|
| 無（兩環境 4 項測試皆通過；只有執行時間不同） | 不需修正 |
