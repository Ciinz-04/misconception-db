"""保留原始結構的數學式解析器（W04）。

sympy 的 parse_expr(evaluate=False) 仍會把 -(x-2) 改寫成 2 - x，診斷需要的括號與符號位置會消失，
所以這裡自己解析成不化簡的 AST；只有在判斷「是否等價」時才轉成 sympy。
不使用 eval；只接受下列節點：數字、單一字母變數、+ - * / ^、括號、等號。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Union

import sympy as sp

PARSER_VERSION = "0.1.0"


# ---------- 節點 ----------
@dataclass(frozen=True)
class Num:
    value: Fraction


@dataclass(frozen=True)
class Sym:
    name: str


@dataclass(frozen=True)
class Paren:
    arg: "Node"


@dataclass(frozen=True)
class Neg:
    arg: "Node"


@dataclass(frozen=True)
class Add:
    left: "Node"
    right: "Node"


@dataclass(frozen=True)
class Sub:
    left: "Node"
    right: "Node"


@dataclass(frozen=True)
class Mul:
    left: "Node"
    right: "Node"
    implicit: bool = False


@dataclass(frozen=True)
class Div:
    left: "Node"
    right: "Node"


@dataclass(frozen=True)
class Pow:
    base: "Node"
    exp: "Node"


@dataclass(frozen=True)
class Eq:
    lhs: "Node"
    rhs: "Node"


Node = Union[Num, Sym, Paren, Neg, Add, Sub, Mul, Div, Pow, Eq]


class ParseError(ValueError):
    pass


# ---------- 斷詞 ----------
_REPLACE = {"−": "-", "–": "-", "×": "*", "·": "*", "÷": "/", "²": "^2", "³": "^3", "＝": "=", "（": "(", "）": ")", "＋": "+"}
_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Za-z])|(\*\*|[-+*/^()=]))")


def _tokens(s: str):
    for a, b in _REPLACE.items():
        s = s.replace(a, b)
    s = s.strip()
    pos, out = 0, []
    while pos < len(s):
        m = _TOKEN.match(s, pos)
        if not m or m.end() == pos:
            raise ParseError(f"無法解析的字元：{s[pos:pos + 5]!r}")
        num, sym, op = m.groups()
        if num is not None:
            out.append(("num", Fraction(num)))
        elif sym is not None:
            out.append(("sym", sym))
        else:
            out.append(("op", "^" if op == "**" else op))
        pos = m.end()
    return out


# ---------- 解析 ----------
class _Parser:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self, kind=None, val=None):
        k, v = self.peek()
        if k is None or (kind and k != kind) or (val is not None and v != val):
            raise ParseError(f"預期 {val or kind}，得到 {v!r}")
        self.i += 1
        return v

    def equation(self):
        lhs = self.expr()
        if self.peek() == ("op", "="):
            self.take("op", "=")
            rhs = self.expr()
            node = Eq(lhs, rhs)
        else:
            node = lhs
        if self.peek()[0] is not None:
            raise ParseError(f"多出的內容：{self.peek()[1]!r}")
        return node

    def expr(self):
        node = self.term()
        while self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()
            rhs = self.term()
            node = Add(node, rhs) if op == "+" else Sub(node, rhs)
        return node

    def term(self):
        node = self.unary()
        while True:
            k, v = self.peek()
            if (k, v) in (("op", "*"), ("op", "/")):
                self.take()
                rhs = self.unary()
                node = Mul(node, rhs) if v == "*" else Div(node, rhs)
            elif k == "sym" or (k, v) == ("op", "("):
                node = Mul(node, self.power(), implicit=True)
            else:
                return node

    def unary(self):
        if self.peek() == ("op", "-"):
            self.take()
            return Neg(self.unary())
        if self.peek() == ("op", "+"):
            self.take()
            return self.unary()
        return self.power()

    def power(self):
        base = self.atom()
        if self.peek() == ("op", "^"):
            self.take()
            return Pow(base, self.unary())
        return base

    def atom(self):
        k, v = self.peek()
        if k == "num":
            self.take()
            return Num(v)
        if k == "sym":
            self.take()
            return Sym(v)
        if (k, v) == ("op", "("):
            self.take()
            inner = self.expr()
            self.take("op", ")")
            return Paren(inner)
        raise ParseError(f"預期數字、變數或括號，得到 {v!r}")


def parse(s: str) -> Node:
    if not isinstance(s, str) or not s.strip():
        raise ParseError("空白輸入")
    return _Parser(_tokens(s)).equation()


# ---------- 輸出 ----------
def _num(f: Fraction) -> str:
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def to_str(n: Node) -> str:
    if isinstance(n, Num):
        return _num(n.value)
    if isinstance(n, Sym):
        return n.name
    if isinstance(n, Paren):
        return f"({to_str(n.arg)})"
    if isinstance(n, Neg):
        return f"-{to_str(n.arg)}"
    if isinstance(n, Add):
        return f"{to_str(n.left)}+{to_str(n.right)}"
    if isinstance(n, Sub):
        return f"{to_str(n.left)}-{to_str(n.right)}"
    if isinstance(n, Mul):
        # 數字乘變數、次方或括號時省略乘號（3x、3x^2、3(x+2)）
        implicit = n.implicit or (isinstance(n.left, Num) and isinstance(n.right, (Sym, Pow, Paren)))
        return f"{to_str(n.left)}{'' if implicit else '*'}{to_str(n.right)}"
    if isinstance(n, Div):
        return f"{to_str(n.left)}/{to_str(n.right)}"
    if isinstance(n, Pow):
        return f"{to_str(n.base)}^{to_str(n.exp)}"
    if isinstance(n, Eq):
        return f"{to_str(n.lhs)}={to_str(n.rhs)}"
    raise TypeError(n)


# ---------- 轉 sympy（只用於比較） ----------
def to_sympy(n: Node):
    if isinstance(n, Num):
        return sp.Rational(n.value.numerator, n.value.denominator)
    if isinstance(n, Sym):
        return sp.Symbol(n.name)
    if isinstance(n, Paren):
        return to_sympy(n.arg)
    if isinstance(n, Neg):
        return -to_sympy(n.arg)
    if isinstance(n, Add):
        return to_sympy(n.left) + to_sympy(n.right)
    if isinstance(n, Sub):
        return to_sympy(n.left) - to_sympy(n.right)
    if isinstance(n, Mul):
        return to_sympy(n.left) * to_sympy(n.right)
    if isinstance(n, Div):
        return to_sympy(n.left) / to_sympy(n.right)
    if isinstance(n, Pow):
        return to_sympy(n.base) ** to_sympy(n.exp)
    if isinstance(n, Eq):
        return sp.Eq(to_sympy(n.lhs), to_sympy(n.rhs), evaluate=False)
    raise TypeError(n)


def equivalent(a: Node, b: Node) -> bool:
    """兩個式子是否等價。方程式比較解集；只用於多項式與一元一次方程式（v0.1 支援範圍）。"""
    if isinstance(a, Eq) != isinstance(b, Eq):
        return False
    if isinstance(a, Eq):
        ea, eb = to_sympy(a), to_sympy(b)
        syms = sorted(ea.free_symbols | eb.free_symbols, key=str)
        if len(syms) != 1:
            return sp.expand(ea.lhs - ea.rhs) == sp.expand(eb.lhs - eb.rhs)
        x = syms[0]
        return sp.solveset(ea, x, sp.S.Reals) == sp.solveset(eb, x, sp.S.Reals)
    return sp.expand(to_sympy(a) - to_sympy(b)) == 0


# ---------- 和式的項 ----------
def terms(n: Node) -> list[tuple[str, Node]]:
    """把最外層的和式拆成 (符號, 項)。括號內不拆；開頭的負號記成 '-'。"""
    if isinstance(n, Add):
        return terms(n.left) + [("+", n.right)]
    if isinstance(n, Sub):
        return terms(n.left) + [("-", n.right)]
    if isinstance(n, Neg):
        return [("-", n.arg)]
    return [("+", n)]


def from_terms(ts: list[tuple[str, Node]]) -> Node:
    """terms() 的反向：依序接回和式。"""
    (s0, t0), rest = ts[0], ts[1:]
    node = t0 if s0 == "+" else Neg(t0)
    for s, t in rest:
        node = Add(node, t) if s == "+" else Sub(node, t)
    return node


def flip(sign: str) -> str:
    return "-" if sign == "+" else "+"


def is_zero(n: Node) -> bool:
    return sp.simplify(to_sympy(n)) == 0


def const_value(n: Node):
    """若節點是常數（不含變數）回傳 Fraction，否則 None。"""
    e = to_sympy(n)
    if e.free_symbols:
        return None
    e = sp.nsimplify(e)
    return Fraction(int(e.p), int(e.q)) if e.is_Rational else None
