"""W05：三態數學驗證與逐行分析（R05）。

compare_step(prev, next, domain) 只回 VALID、INVALID、UNKNOWN：
- VALID：可以證明兩行等價。
- INVALID：可以證明兩行不等價（只有這種才進入錯誤規則匹配）。
- UNKNOWN：無法證明（解析失敗、超出支援範圍、定義域條件未說明、兩邊乘了可能為 0 的式子）。
不用隨機代入當證明；保留原式與 AST，等價判斷只在正規化的副本上做。
"""
from __future__ import annotations

from dataclasses import dataclass, field

import sympy as sp

from engine.mathast import PARSER_VERSION, Eq, ParseError, parse, to_str, to_sympy
from engine.quality import check_quality

CHECK_VERSION = "0.1.0"
VALID, INVALID, UNKNOWN = "VALID", "INVALID", "UNKNOWN"


@dataclass(frozen=True)
class StepResult:
    state: str
    reasons: tuple = field(default_factory=tuple)


def _nonzero_declared(domain) -> set:
    return {str(s) for s in (domain or {}).get("nonzero", [])}


def _var_denominators(n) -> set:
    """原式（AST）中含變數的分母，例如 x/x 的 x、1/(x-1) 的 x-1。
    要看 AST 而不是 sympy：sympy 一建立 x/x 就自動變成 1，分母資訊會消失。"""
    from engine.mathast import Div, Pow
    dens, stack = set(), [n]
    while stack:
        t = stack.pop()
        if isinstance(t, Div) and to_sympy(t.right).free_symbols:
            dens.add(sp.sstr(sp.factor(to_sympy(t.right))))
        if isinstance(t, Pow) and to_sympy(t.base).free_symbols and (to_sympy(t.exp).is_negative):
            dens.add(sp.sstr(sp.factor(to_sympy(t.base))))
        stack.extend(v for v in vars(t).values() if hasattr(v, "__dataclass_fields__"))
    return dens


def _supported(e) -> bool:
    """v0.1 支援：有理係數的多項式或有理式（整數次方）。根號、非整數次方等回 UNKNOWN。"""
    for t in sp.preorder_traversal(e):
        if isinstance(t, sp.Pow) and not (t.exp.is_Integer):
            return False
        if isinstance(t, sp.Function):
            return False
    return True


def _compare_expr(pa, pb, domain):
    a, b = to_sympy(pa), to_sympy(pb)
    if not (_supported(a) and _supported(b)):
        return StepResult(UNKNOWN, ("UNSUPPORTED_NODE",))
    if sp.simplify(a - b) != 0:
        return StepResult(INVALID, ("NOT_EQUIVALENT",))
    # 化簡後相等，但上一行有變數分母而下一行消掉了：除非已宣告不為 0，否則無法證明（例如 x/x → 1）
    nz = _nonzero_declared(domain)
    lost = [d for d in _var_denominators(pa) - _var_denominators(pb) if d not in nz]
    if lost:
        return StepResult(UNKNOWN, ("DOMAIN_RESTRICTION_UNSTATED",) + tuple(f"DENOM:{d}" for d in lost))
    return StepResult(VALID, ())


def _solutions(eq, x):
    return sp.solveset(eq, x, sp.S.Reals)


def _compare_eq(p, q, domain):
    pe, qe = to_sympy(p), to_sympy(q)
    if not (_supported(pe.lhs - pe.rhs) and _supported(qe.lhs - qe.rhs)):
        return StepResult(UNKNOWN, ("UNSUPPORTED_NODE",))
    syms = sorted((pe.free_symbols | qe.free_symbols), key=str)
    fp, fq = sp.together(pe.lhs - pe.rhs), sp.together(qe.lhs - qe.rhs)
    if len(syms) != 1:
        # 多變數：只處理「兩式差一個非零常數倍」的情形
        if not syms:
            return StepResult(VALID if (fp == 0) == (fq == 0) else INVALID, ())
        ratio = sp.simplify(fq / fp) if fp != 0 else None
        if ratio is not None and not ratio.free_symbols and ratio != 0:
            return StepResult(VALID, ())
        return StepResult(UNKNOWN, ("MULTIVARIABLE_UNSUPPORTED",))
    x = syms[0]
    sp_, sq = _solutions(pe, x), _solutions(qe, x)
    if not (isinstance(sp_, sp.FiniteSet) or sp_ in (sp.S.EmptySet, sp.S.Reals)):
        return StepResult(UNKNOWN, ("SOLUTION_SET_UNRESOLVED",))
    if sp_ == sq:
        return StepResult(VALID, ())
    lost, extra = sp.Complement(sp_, sq), sp.Complement(sq, sp_)
    if lost != sp.S.EmptySet:
        # 下一行少了解（例如 x²=x 兩邊除以 x 得 x=1，漏掉 0）：可確認錯誤
        return StepResult(INVALID, ("LOST_SOLUTION",))
    # 只多出解：檢查是否來自兩邊乘以可能為 0 的式子
    ratio = sp.simplify(fq / fp) if fp != 0 else None
    if ratio is not None and ratio.free_symbols:
        zeros = sp.solveset(sp.numer(sp.together(ratio)), x, sp.S.Reals)
        if extra.is_subset(zeros):
            return StepResult(UNKNOWN, ("MULTIPLIED_BY_EXPRESSION", f"FACTOR:{sp.sstr(ratio)}"))
    return StepResult(INVALID, ("EXTRA_SOLUTION",))


def compare_step(prev: str, nxt: str, domain: dict | None = None) -> StepResult:
    try:
        p, q = parse(prev), parse(nxt)
    except ParseError as e:
        return StepResult(UNKNOWN, ("PARSE_FAILED",))
    if isinstance(p, Eq) != isinstance(q, Eq):
        return StepResult(UNKNOWN, ("FORM_CHANGED",))
    try:
        if isinstance(p, Eq):
            return _compare_eq(p, q, domain)
        return _compare_expr(p, q, domain)
    except (ZeroDivisionError, sp.SympifyError, TypeError, NotImplementedError):
        return StepResult(UNKNOWN, ("CHECK_FAILED",))


@dataclass
class Analysis:
    """逐行分析結果。status：INSUFFICIENT、REPROCESS、UNRESOLVED_KU、ERROR_FOUND、NO_ERROR_OBSERVED。"""
    status: str
    reason_codes: tuple
    raw_lines: tuple
    ast_lines: tuple            # 每行解析後的字串（未化簡）；解析失敗為 None
    transitions: list           # [(i, state, reasons)]，第 i 行 → 第 i+1 行
    earliest_confirmed_error: int | None = None   # 最早可確認錯誤的轉換位置
    uncertain_prefix: bool = False                 # 該錯誤之前有 UNKNOWN：只能稱「最早可確認錯誤」，不能稱「第一個錯誤」
    rule_matches: list = field(default_factory=list)  # [(rule_id, rule_version, 預測文字)]
    versions: dict = field(default_factory=dict)


def analyze_attempt(attempt: dict, ku_id: str | None, rules: dict | None = None, domain: dict | None = None) -> Analysis:
    versions = {"parser": PARSER_VERSION, "check": CHECK_VERSION}
    qr = check_quality(attempt)
    if qr.action != "PROCEED":
        return Analysis(qr.action, qr.reason_codes, qr.raw_lines, (), [], versions=versions)
    lines = qr.raw_lines
    asts = []
    for l in lines:
        try:
            asts.append(to_str(parse(l)))
        except ParseError:
            asts.append(None)
    if not ku_id:
        # KU 不明：不判對錯、不歸因
        return Analysis("UNRESOLVED_KU", ("UNRESOLVED_KU",), lines, tuple(asts), [], versions=versions)
    trans, uncertain = [], False
    for i in range(len(lines) - 1):
        r = compare_step(lines[i], lines[i + 1], domain)
        trans.append((i, r.state, r.reasons))
        if r.state == UNKNOWN:
            uncertain = True
        if r.state == INVALID:
            matches = []
            if rules and asts[i] is not None:
                from engine.rules.base import reproduce
                for rule in rules.values():
                    for pr in reproduce(rule, lines[i], lines[i + 1], domain):
                        matches.append((rule.rule_id, rule.version, pr.text))
            codes = ("EARLIEST_CONFIRMED_ERROR",) + (("UNCERTAIN_PREFIX",) if uncertain else ())
            return Analysis("ERROR_FOUND", codes, lines, tuple(asts), trans, i, uncertain, matches, versions)
    if any(s == UNKNOWN for _, s, _ in trans):
        return Analysis("INSUFFICIENT", ("UNVERIFIED_STEPS",), lines, tuple(asts), trans, versions=versions)
    return Analysis("NO_ERROR_OBSERVED", (), lines, tuple(asts), trans, versions=versions)
