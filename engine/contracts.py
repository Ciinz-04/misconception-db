"""資料契約檢查（R03）。

用法：
    from engine.contracts import validate, ContractError
    errors = validate("attempt", obj)      # 回傳結構化錯誤清單；空清單表示通過
    check("attempt", obj)                  # 不通過時丟出 ContractError
"""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"
KINDS = ("misconception", "mc_instance", "item_template", "attempt", "diagnosis_event", "practice_plan")


@dataclass(frozen=True)
class ContractIssue:
    kind: str        # 哪一種契約
    path: str        # 出錯的欄位位置，例如 "items/0/source"；根層為 ""
    validator: str   # 違反的規則種類：required、enum、pattern、const、type ...
    message: str     # jsonschema 的原始訊息

    def to_dict(self) -> dict:
        return asdict(self)


class ContractError(ValueError):
    def __init__(self, issues: list[ContractIssue]):
        self.issues = issues
        super().__init__("; ".join(f"{i.kind}:{i.path or '(root)'}:{i.validator}" for i in issues))


@lru_cache(maxsize=None)
def _validator(kind: str) -> Draft202012Validator:
    if kind not in KINDS:
        raise KeyError(f"unknown contract kind: {kind}")
    schema = json.loads((SCHEMA_DIR / f"{kind}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def _leaf_errors(err):
    # if/then、anyOf 會把真正的原因包在 context 裡；展開到最內層，訊息才看得懂
    if err.context:
        for sub in err.context:
            yield from _leaf_errors(sub)
    else:
        yield err


def validate(kind: str, obj) -> list[ContractIssue]:
    issues = []
    for err in _validator(kind).iter_errors(obj):
        for leaf in _leaf_errors(err):
            issues.append(ContractIssue(kind, "/".join(map(str, leaf.absolute_path)), str(leaf.validator), leaf.message))
    return sorted(set(issues), key=lambda i: (i.path, i.validator, i.message))


def check(kind: str, obj) -> None:
    issues = validate(kind, obj)
    if issues:
        raise ContractError(issues)


def contract_version(kind: str) -> str:
    return _validator(kind).schema["x-contract-version"]
