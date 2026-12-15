"""三條代表規則（R04）：EQ-07b 負號只改第一項、EQ-07a 分配律只乘第一項、EQ-08a 移項未變號。

目前支援範圍（v0.1.0）：
- 只看最外層和式的項（方程式則分別看左右兩邊）；括號內再有括號的情形不處理。
- EQ-07a 的乘數限定為常數（整數或分數），且這一項前面是加號。
- EQ-08a 限定左邊只有 x（係數 1）與一個常數項；x 係數不是 1 的模板尚未支援。
"""
from __future__ import annotations

import sympy as sp

from engine.mathast import (Add, Eq, Mul, Neg, Node, Num, Paren, Pow, Sub, Sym, const_value, equivalent, flip,
                            from_terms, parse, terms, to_sympy)
from engine.rules.base import Prediction, rebuild, sides


def final_form(n: Node) -> Node:
    """化成最後答案：方程式解出未知數，式子展開。"""
    e = to_sympy(n)
    if isinstance(n, Eq):
        x = sorted(e.free_symbols, key=str)
        if len(x) == 1:
            sol = sp.solve(e, x[0])
            if len(sol) == 1:
                return Eq(Sym(str(x[0])), parse(sp.sstr(sol[0])))
        return Eq(parse(sp.sstr(sp.expand(e.lhs - e.rhs))), Num(0))
    return parse(sp.sstr(sp.expand(e)))


class _Rule:
    rule_id = ""
    version = "0.1.0"
    explain_id = ""

    def _sites(self, n: Node):
        """回傳 [(位置, 錯誤版本, 正確版本)]，只收錯誤版本與正確版本不等價的位置。"""
        raise NotImplementedError

    def triggers(self, prev_ast, params=None, domain=None) -> bool:
        return bool(self._sites(prev_ast))

    def step(self, prev_ast, params=None, domain=None) -> list[Prediction]:
        return [Prediction(b, self.rule_id, self.version, where, self.explain_id) for where, b, _ in self._sites(prev_ast)]

    def correct_step(self, prev_ast) -> list[Node]:
        return [c for _, _, c in self._sites(prev_ast)]

    def solve(self, params, domain=None) -> list[Prediction]:
        prob = parse(params["problem"]) if isinstance(params.get("problem"), str) else params["problem"]
        return [Prediction(final_form(b), self.rule_id, self.version, where, self.explain_id, kind="final_only")
                for where, b, _ in self._sites(prob)]

    def _keep(self, n, side, ts_bug, ts_ok, where):
        bug, ok = rebuild(n, side, from_terms(ts_bug)), rebuild(n, side, from_terms(ts_ok))
        return None if equivalent(bug, ok) else (where, bug, ok)


class NegFirstOnly(_Rule):
    """EQ-07b：括號前是負號，只改括號內第一項的符號。"""
    rule_id, explain_id = "EQ-07b", "EXP-EQ-07b-01"

    def _sites(self, n):
        out = []
        for side, expr in sides(n):
            ts = terms(expr)
            for i, (s, t) in enumerate(ts):
                if s != "-" or not isinstance(t, Paren):
                    continue
                inner = terms(t.arg)
                if len(inner) < 2:
                    continue
                bug = ts[:i] + [(flip(inner[0][0]), inner[0][1])] + inner[1:] + ts[i + 1:]
                ok = ts[:i] + [(flip(si), ti) for si, ti in inner] + ts[i + 1:]
                hit = self._keep(n, side, bug, ok, f"{side}.term[{i}]")
                if hit:
                    out.append(hit)
        return out


def _times(a: Node, t: Node) -> Node:
    # 3x、3x^2、3(…) 寫成隱含乘法；係數乘係數（4·2x）寫成 4*2x，避免印成 42x
    return Mul(a, t, implicit=isinstance(t, (Sym, Pow, Paren)))


class DistFirstOnly(_Rule):
    """EQ-07a：括號外的數只乘括號內第一項。"""
    rule_id, explain_id = "EQ-07a", "EXP-EQ-07a-01"

    def _sites(self, n):
        out = []
        for side, expr in sides(n):
            ts = terms(expr)
            for i, (s, t) in enumerate(ts):
                if s != "+" or not isinstance(t, Mul):
                    continue
                if isinstance(t.right, Paren) and const_value(t.left) is not None:
                    a, g = t.left, t.right
                elif isinstance(t.left, Paren) and const_value(t.right) is not None:
                    a, g = t.right, t.left
                else:
                    continue
                if const_value(a) in (0, 1):
                    continue
                inner = terms(g.arg)
                if len(inner) < 2:
                    continue
                bug = ts[:i] + [(inner[0][0], _times(a, inner[0][1]))] + inner[1:] + ts[i + 1:]
                ok = ts[:i] + [(si, _times(a, ti)) for si, ti in inner] + ts[i + 1:]
                hit = self._keep(n, side, bug, ok, f"{side}.term[{i}]")
                if hit:
                    out.append(hit)
        return out


class MoveNoSign(_Rule):
    """EQ-08a：移項時不變號（x + c = d 寫成 x = d + c）。"""
    rule_id, explain_id = "EQ-08a", "EXP-EQ-08a-01"

    def _sites(self, n):
        if not isinstance(n, Eq) or to_sympy(n.rhs).free_symbols:
            return []
        ts = terms(n.lhs)
        if len(ts) != 2:
            return []
        xs = [(s, t) for s, t in ts if isinstance(t, Sym)]
        cs = [(s, t) for s, t in ts if const_value(t) is not None]
        if len(xs) != 1 or len(cs) != 1 or xs[0][0] != "+":
            return []
        x, (s, c) = xs[0][1], cs[0]
        if const_value(c) == 0:
            return []
        bug = Eq(x, Add(n.rhs, c) if s == "+" else Sub(n.rhs, c))
        ok = Eq(x, Sub(n.rhs, c) if s == "+" else Add(n.rhs, c))
        return [] if equivalent(bug, ok) else [("lhs.const", bug, ok)]

    def solve(self, params, domain=None):
        if "problem" not in params:
            params = {"problem": f"x+{params['c']}={params['d']}"}
        return super().solve(params, domain)


RULES = {r.rule_id: r for r in (NegFirstOnly(), DistFirstOnly(), MoveNoSign())}
