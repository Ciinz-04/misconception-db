"""檢查 JSON 檔是否符合 schemas/ 的契約。

用法：python tools/validate.py                  # 檢查 tests/contracts/examples 的所有有效例
      python tools/validate.py 檔案.json 契約名稱   # 例：python tools/validate.py a.json attempt
"""
import json, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from engine.contracts import validate  # noqa: E402


def check(path, kind):
    issues = validate(kind, json.loads(Path(path).read_text(encoding="utf-8")))
    for i in issues:
        print(f"  ✗ {path}：{i.path or '(根)'}：{i.validator}：{i.message}")
    print(("✓ " if not issues else "✗ ") + f"{path}（{kind}）")
    return not issues


if len(sys.argv) == 3:
    ok = check(sys.argv[1], sys.argv[2])
else:
    ok = all([check(p, p.parent.name) for p in sorted((root / "tests/contracts/examples").glob("*/valid_*.json"))])
sys.exit(0 if ok else 1)
