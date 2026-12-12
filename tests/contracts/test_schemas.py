"""W03 契約測試：有效例必須通過；無效例必須得到結構化錯誤，且違反的是預期的那一條規則。"""
import json
from pathlib import Path

import pytest

from engine.contracts import KINDS, ContractError, ContractIssue, check, contract_version, validate

EX = Path(__file__).parent / "examples"
EXPECTED = json.loads((EX / "expected.json").read_text(encoding="utf-8"))


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


VALID = sorted(EX.glob("*/valid_*.json"))
INVALID = sorted(EX.glob("*/invalid_*.json"))


def test_every_kind_has_3_valid_and_3_invalid():
    for kind in KINDS:
        assert len(list((EX / kind).glob("valid_*.json"))) >= 3, kind
        assert len(list((EX / kind).glob("invalid_*.json"))) >= 3, kind


def test_every_invalid_example_has_expectation():
    names = {f"{p.parent.name}/{p.name}" for p in INVALID}
    assert names == set(EXPECTED)


@pytest.mark.parametrize("path", VALID, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_valid_examples_pass(path):
    assert validate(path.parent.name, load(path)) == []


@pytest.mark.parametrize("path", INVALID, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_invalid_examples_raise_structured_error(path):
    kind, exp = path.parent.name, EXPECTED[f"{path.parent.name}/{path.name}"]
    with pytest.raises(ContractError) as info:
        check(kind, load(path))
    issues = info.value.issues
    assert issues and all(isinstance(i, ContractIssue) for i in issues)
    assert all(set(i.to_dict()) == {"kind", "path", "validator", "message"} for i in issues)
    assert any(i.validator == exp["validator"] and i.path == exp["path"] for i in issues), [i.to_dict() for i in issues]


@pytest.mark.parametrize("kind", KINDS)
def test_empty_string_is_not_an_id(kind):
    obj = load(EX / kind / "valid_1.json")
    id_field = next(k for k in obj if k.endswith("_id"))
    obj[id_field] = ""
    assert validate(kind, obj), f"{kind}.{id_field} 接受了空字串"


def test_attempt_status_cases():
    """attempt 要分得出空白、缺資料、未提交；缺資料不能冒充空白。"""
    statuses = {load(p)["submission_status"]: load(p) for p in (EX / "attempt").glob("valid_*.json")}
    assert {"submitted", "blank", "missing", "unsubmitted"} <= set(statuses)
    assert statuses["blank"]["raw_lines"] == []
    assert statuses["missing"]["raw_lines"] is None
    assert statuses["unsubmitted"]["raw_lines"] is None


def test_unknown_ku_is_unresolved_not_fabricated():
    d = load(EX / "diagnosis_event" / "valid_3.json")
    assert d["ku_id"] is None and d["evidence_status"] == "UNRESOLVED"
    assert validate("diagnosis_event", d) == []


@pytest.mark.parametrize("kind", KINDS)
def test_contract_version_is_frozen(kind):
    assert contract_version(kind) == "0.1.0"
