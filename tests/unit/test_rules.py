"""W04：三條代表規則的測試。

每條規則：5 個正例（觸發且能重現錯誤的下一行）、5 個不觸發例、退化例、等價表示、獨立例，
另加性質測試：在合法參數範圍內，錯誤預測都能重現且不等於正解。
"""
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from engine.mathast import ParseError, equivalent, parse, to_str
from engine.rules import RULES, reproduce

R07b, R07a, R08a = RULES["EQ-07b"], RULES["EQ-07a"], RULES["EQ-08a"]


def wrong_next(rule, prev):
    return [p.text for p in rule.step(parse(prev))]


# ---------- 解析器 ----------
def test_parser_keeps_structure():
    assert to_str(parse("-(x-2)")) == "-(x-2)"
    assert to_str(parse("5x - (2x - 3)")) == "5x-(2x-3)"
    assert to_str(parse("3(x+2)")) == "3(x+2)"
    assert to_str(parse("x+3=7")) == "x+3=7"


def test_parser_accepts_unicode_and_rejects_junk():
    assert to_str(parse("5x² − 2x − (4 − 3x)")) == "5x^2-2x-(4-3x)"
    for bad in ["", "x+", "__import__('os')", "x$2", "(x+1", "x==2"]:
        with pytest.raises(ParseError):
            parse(bad)


def test_equivalence():
    assert equivalent(parse("x+x"), parse("2x"))
    assert not equivalent(parse("-x-2"), parse("-x+2"))
    assert equivalent(parse("x=10"), parse("x=7+3"))
    assert not equivalent(parse("x=10"), parse("x=4"))


# ---------- EQ-07b 負號只改第一項 ----------
POS_07b = [
    ("-(x-2)", "-x-2"),
    ("5x-(2x-3)", "5x-2x-3"),
    ("(5x^2-2x)-(4-3x)", "(5x^2-2x)-4-3x"),
    ("7-(2+3)", "7-2+3"),
    ("a-(b+c-d)", "a-b+c-d"),
]
NEG_07b = ["-(x)", "x-(2)", "5x+(2x-3)", "3(x-2)", "x-2"]


@pytest.mark.parametrize("prev,nxt", POS_07b)
def test_07b_positive(prev, nxt):
    assert R07b.triggers(parse(prev))
    assert reproduce(R07b, prev, nxt), (prev, wrong_next(R07b, prev))


@pytest.mark.parametrize("prev", NEG_07b)
def test_07b_not_triggered(prev):
    assert not R07b.triggers(parse(prev))


def test_07b_degenerate_second_term_zero():
    # 第二項為 0：錯答等於正解，不能當證據
    assert not R07b.triggers(parse("-(x+0)"))
    assert not R07b.triggers(parse("x-(2x-0)"))


def test_07b_correct_answer_is_not_matched():
    assert not reproduce(R07b, "-(x-2)", "-x+2")


def test_07b_equivalent_representations():
    assert reproduce(R07b, "-(-2+x)", "2+x")
    assert reproduce(R07b, "-(x-2)", "-2-x")
    assert reproduce(R07b, "−(x−2)", "−x−2")


def test_07b_independent_cap_114_02():
    # 114 年會考第 2 題選項 D：(5x²−2x)−(4−3x) = 5x²−5x−4
    final = R07b.solve({"problem": "(5x^2-2x)-(4-3x)"})
    assert final and equivalent(final[0].expr, parse("5x^2-5x-4"))
    assert final[0].kind == "final_only"
    assert not equivalent(final[0].expr, parse("5x^2+x-4"))  # 正答 B


def test_07b_in_equation():
    assert reproduce(R07b, "3x-(x-4)=10", "3x-x-4=10")


def test_07b_value_check_from_plan():
    # 計畫 R04：x = 5 時，原式 -3、錯式 -7
    import sympy as sp
    pred = R07b.step(parse("-(x-2)"))[0]
    from engine.mathast import to_sympy
    assert to_sympy(parse("-(x-2)")).subs("x", 5) == -3
    assert to_sympy(pred.expr).subs("x", 5) == -7


@settings(max_examples=60, deadline=None)
@given(a=st.integers(1, 9), b=st.integers(-9, 9).filter(lambda v: v != 0))
def test_07b_property(a, b):
    prev = f"-({a}x+{b})" if b > 0 else f"-({a}x-{-b})"
    preds = R07b.step(parse(prev))
    assert len(preds) == 1
    from engine.mathast import to_sympy
    import sympy as sp
    x = sp.Symbol("x")
    assert sp.expand(to_sympy(preds[0].expr) - (-a * x + b)) == 0
    assert not equivalent(preds[0].expr, R07b.correct_step(parse(prev))[0])


# ---------- EQ-07a 分配律只乘第一項 ----------
POS_07a = [
    ("3(x+2)", "3x+2"),
    ("2(x-5)", "2x-5"),
    ("x+4(2x+1)", "x+8x+1"),
    ("(x+3)*5", "5x+3"),
    ("-3(x+2)", "-3x+2"),
]
NEG_07a = ["1(x+2)", "3(x)", "3x+2", "x-4(2x+1)", "3(x+0)"]


@pytest.mark.parametrize("prev,nxt", POS_07a)
def test_07a_positive(prev, nxt):
    assert R07a.triggers(parse(prev))
    assert reproduce(R07a, prev, nxt), (prev, wrong_next(R07a, prev))


@pytest.mark.parametrize("prev", NEG_07a)
def test_07a_not_triggered(prev):
    assert not R07a.triggers(parse(prev))


def test_07a_degenerate():
    assert not R07a.triggers(parse("0(x+2)"))      # 乘數 0
    assert not R07a.triggers(parse("1(x+2)"))      # a = 1：錯答等於正解
    assert not R07a.triggers(parse("3(x+0)"))      # c = 0


def test_07a_correct_answer_is_not_matched():
    assert not reproduce(R07a, "3(x+2)", "3x+6")


def test_07a_equivalent_representations():
    assert reproduce(R07a, "3(2+x)", "6+x")
    assert reproduce(R07a, "3(x+2)", "2+3x")
    assert reproduce(R07a, "3*(x+2)", "x*3+2")


def test_07a_independent_equation():
    # 獨立例：解 2(x+3)=10 時只乘第一項 → 2x+3=10
    assert reproduce(R07a, "2(x+3)=10", "2x+3=10")
    final = R07a.solve({"problem": "2(x+3)=10"})
    assert equivalent(final[0].expr, parse("x=7/2"))


def test_07a_fraction_multiplier():
    assert reproduce(R07a, "1/2(4x+6)", "2x+6")


@settings(max_examples=60, deadline=None)
@given(a=st.integers(2, 9), b=st.integers(1, 9), c=st.integers(1, 9))
def test_07a_property(a, b, c):
    preds = R07a.step(parse(f"{a}({b}x+{c})"))
    assert len(preds) == 1
    assert equivalent(preds[0].expr, parse(f"{a * b}x+{c}"))
    assert not equivalent(preds[0].expr, parse(f"{a * b}x+{a * c}"))


# ---------- EQ-08a 移項未變號 ----------
POS_08a = [
    ("x+3=7", "x=10"),
    ("x-5=2", "x=-3"),
    ("4+x=9", "x=13"),
    ("x+3=7", "x=7+3"),
    ("x-1/2=1", "x=1/2"),
]
NEG_08a = ["x+0=7", "2x+3=7", "x+3", "x=7", "x+y=7"]


@pytest.mark.parametrize("prev,nxt", POS_08a)
def test_08a_positive(prev, nxt):
    assert R08a.triggers(parse(prev))
    assert reproduce(R08a, prev, nxt), (prev, wrong_next(R08a, prev))


@pytest.mark.parametrize("prev", NEG_08a)
def test_08a_not_triggered(prev):
    assert not R08a.triggers(parse(prev))


def test_08a_correct_answer_is_not_matched():
    assert not reproduce(R08a, "x+3=7", "x=4")


def test_08a_solve_from_params():
    # 計畫 R04：x+3=7 → 錯答 x=10
    final = R08a.solve({"c": 3, "d": 7})
    assert equivalent(final[0].expr, parse("x=10"))


def test_08a_independent_negative_constant():
    assert reproduce(R08a, "-3+x=5", "x=2")


@settings(max_examples=60, deadline=None)
@given(c=st.integers(-20, 20).filter(lambda v: v != 0), d=st.integers(-20, 20))
def test_08a_property(c, d):
    prev = f"x+{c}={d}" if c > 0 else f"x-{-c}={d}"
    preds = R08a.step(parse(prev))
    assert len(preds) == 1
    assert equivalent(preds[0].expr, parse(f"x={d + c}"))
    assert not equivalent(preds[0].expr, parse(f"x={d - c}"))


# ---------- 三條規則互不干擾 ----------
def test_rules_do_not_claim_each_others_cases():
    assert not R07a.triggers(parse("-(x-2)"))
    assert not R07b.triggers(parse("3(x+2)"))
    assert not R08a.triggers(parse("-(x-2)"))
