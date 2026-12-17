"""W05：品質檢查與三態數學驗證。包含計畫 R05 的六種必測輸入。"""
import pytest

from engine.math_check import INVALID, UNKNOWN, VALID, analyze_attempt, compare_step
from engine.quality import check_quality
from engine.rules import RULES


def att(lines, status="submitted", qstatus="ok", conf=0.95, flags=()):
    return {"event_id": "EV-T", "learner_id": "L-T", "question_id": "Q-T", "attempt_id": "AT-T", "batch_id": "B-T",
            "timestamp": "2026-12-15T10:00:00+08:00", "submission_status": status,
            "raw_lines": list(lines) if lines is not None else None,
            "quality": None if status != "submitted" else {"status": qstatus, "confidence": conf, "flags": list(flags)},
            "hint_seen": False, "answer_seen": False, "parent_attempt_id": None}


# ---------- R05 六種必測輸入 ----------
def test_r05_1_valid_step_is_not_error():
    assert compare_step("x+x", "2x").state == VALID


def test_r05_2_distribution_invalid_and_rule_reproduces():
    assert compare_step("3(x+2)", "3x+2").state == INVALID
    a = analyze_attempt(att(["3(x+2)", "3x+2"]), "A-7-1-4", RULES)
    assert a.status == "ERROR_FOUND" and ("EQ-07a" in {m[0] for m in a.rule_matches})


def test_r05_3_x_over_x_needs_domain():
    r = compare_step("x/x", "1")
    assert r.state == UNKNOWN and "DOMAIN_RESTRICTION_UNSTATED" in r.reasons
    assert compare_step("x/x", "1", {"nonzero": ["x"]}).state == VALID


def test_r05_4_multiply_both_sides_by_x():
    # 1/x = 2 → 1 = 2x：解集相同（x=0 本來就不在定義域）
    assert compare_step("1/x=2", "1=2x").state == VALID
    # x = 2 → x² = 2x：多出 x=0，來自乘以可能為 0 的 x，無法證明前提 → UNKNOWN
    r = compare_step("x=2", "x^2=2x")
    assert r.state == UNKNOWN and "MULTIPLIED_BY_EXPRESSION" in r.reasons
    # x² = x → x = 1：兩邊除以 x 漏掉 0 → 可確認錯誤
    r = compare_step("x^2=x", "x=1")
    assert r.state == INVALID and "LOST_SOLUTION" in r.reasons


@pytest.mark.parametrize("flag", ["minus_sign", "fraction_scope"])
def test_r05_5_ambiguity_reprocess_then_fallback(flag):
    # 第一次：請辨識端重處理；不因規則剛好符合就解除歧義
    a = analyze_attempt(att(["-(x-2)", "-x-2"], qstatus="ambiguous", flags=[flag]), "A-7-1-4", RULES)
    assert a.status == "REPROCESS" and not a.rule_matches
    # 重處理後仍有歧義：回退，不判斷
    a = analyze_attempt(att(["-(x-2)", "-x-2"], qstatus="ambiguous", flags=[flag, "reprocessed"]), "A-7-1-4", RULES)
    assert a.status == "INSUFFICIENT" and "STILL_AMBIGUOUS_AFTER_REPROCESS" in a.reason_codes


def test_r05_6_unknown_prefix_then_invalid():
    a = analyze_attempt(att(["x/x+3(x+2)", "1+3(x+2)", "1+3x+2"]), "A-7-1-4", RULES)
    assert a.transitions[0][1] == UNKNOWN
    assert a.status == "ERROR_FOUND" and a.earliest_confirmed_error == 1
    assert a.uncertain_prefix and "UNCERTAIN_PREFIX" in a.reason_codes
    assert "EQ-07a" in {m[0] for m in a.rule_matches}


# ---------- 提交狀態 ----------
@pytest.mark.parametrize("status,code", [("blank", "BLANK"), ("skipped", "SKIPPED"),
                                         ("missing", "MISSING_DATA"), ("unsubmitted", "UNSUBMITTED")])
def test_no_content_is_insufficient(status, code):
    lines = [] if status == "blank" else None
    q = check_quality(att(lines, status=status))
    assert q.action == "INSUFFICIENT" and q.reason_codes == (code,)


def test_missing_is_not_reported_as_blank():
    assert check_quality(att(None, status="missing")).reason_codes != check_quality(att([], status="blank")).reason_codes


# ---------- 第一位辨識品質 fixture ----------
@pytest.mark.parametrize("flags,conf,action", [
    ((), 0.95, "PROCEED"),
    (("minus_sign",), 0.95, "REPROCESS"),
    (("exponent",), 0.95, "REPROCESS"),
    (("fraction_scope",), 0.95, "REPROCESS"),
    (("line_split",), 0.95, "REPROCESS"),
    ((), 0.4, "REPROCESS"),
    (("line_split", "reprocessed"), 0.95, "INSUFFICIENT"),
])
def test_recognition_quality_fixture(flags, conf, action):
    assert check_quality(att(["x+1", "x+1"], flags=flags, conf=conf)).action == action


def test_recognition_failed():
    assert check_quality(att(["x"], qstatus="failed")).action == "INSUFFICIENT"


# ---------- 解析與範圍 ----------
def test_parse_failure_is_unknown_not_error():
    r = compare_step("x+", "x")
    assert r.state == UNKNOWN and "PARSE_FAILED" in r.reasons


def test_unsupported_node_is_unknown():
    assert compare_step("x^(1/2)", "x^0.5").state == UNKNOWN


def test_form_change_is_unknown():
    assert compare_step("x+3", "x=4").state == UNKNOWN


def test_equation_steps():
    assert compare_step("x+3=7", "x=4").state == VALID
    assert compare_step("x+3=7", "x=10").state == INVALID
    assert compare_step("2x=6", "x=3").state == VALID


def test_raw_and_ast_are_kept():
    a = analyze_attempt(att(["-(x-2)", "-x-2"]), "A-7-1-4", RULES)
    assert a.raw_lines == ("-(x-2)", "-x-2")
    assert a.ast_lines == ("-(x-2)", "-x-2")      # 原式結構未被化簡
    assert a.versions["parser"] and a.versions["check"]


# ---------- 回放：UNKNOWN 不被當成錯誤或強歸因 ----------
REPLAY = [
    (["x+x", "2x"], "NO_ERROR_OBSERVED"),
    (["3(x+2)", "3x+2"], "ERROR_FOUND"),
    (["x/x", "1"], "INSUFFICIENT"),
    (["x=2", "x^2=2x"], "INSUFFICIENT"),
    (["x+", "x"], "INSUFFICIENT"),
    (["5x-(2x-3)", "5x-2x-3", "3x-3"], "ERROR_FOUND"),
    (["x+3=7", "x=10"], "ERROR_FOUND"),
    (["x+3=7", "x=4"], "NO_ERROR_OBSERVED"),
]


@pytest.mark.parametrize("lines,status", REPLAY)
def test_replay(lines, status):
    a = analyze_attempt(att(lines), "A-7-1-4", RULES)
    assert a.status == status
    if status != "ERROR_FOUND":
        assert not a.rule_matches


def test_unknown_ku_does_not_judge():
    a = analyze_attempt(att(["3(x+2)", "3x+2"]), None, RULES)
    assert a.status == "UNRESOLVED_KU" and not a.transitions and not a.rule_matches
