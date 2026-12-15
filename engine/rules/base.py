"""錯誤規則介面（R04）與共用工具。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from engine.mathast import Eq, Node, equivalent, parse, to_str


@dataclass(frozen=True)
class Prediction:
    expr: Node                 # 預測的下一行（未化簡的 AST）
    rule_id: str
    rule_version: str
    affected: str              # 受影響的位置，例如 "lhs.term[1]"
    explain_id: str            # 局部說明模板 ID
    kind: str = "step"         # "step"：逐步預測；"final_only"：只有最終答案
    assumptions: tuple = field(default_factory=tuple)

    @property
    def text(self) -> str:
        return to_str(self.expr)


class BuggyRule(Protocol):
    rule_id: str
    version: str

    def triggers(self, prev_ast: Node, params: dict | None = None, domain: dict | None = None) -> bool: ...
    def step(self, prev_ast: Node, params: dict | None = None, domain: dict | None = None) -> list[Prediction]: ...
    def solve(self, params: dict, domain: dict | None = None) -> list[Prediction]: ...


def sides(n: Node):
    """回傳要檢查的式子：方程式的左右兩邊，或單一式子。"""
    return [("lhs", n.lhs), ("rhs", n.rhs)] if isinstance(n, Eq) else [("expr", n)]


def rebuild(n: Node, side: str, new_side: Node) -> Node:
    if side == "lhs":
        return Eq(new_side, n.rhs)
    if side == "rhs":
        return Eq(n.lhs, new_side)
    return new_side


def reproduce(rule: BuggyRule, prev: str | Node, nxt: str | Node, domain: dict | None = None) -> list[Prediction]:
    """規則能否從學生的上一行重現下一行：回傳所有等價於下一行的預測（可能多個）。"""
    p = parse(prev) if isinstance(prev, str) else prev
    q = parse(nxt) if isinstance(nxt, str) else nxt
    if not rule.triggers(p, None, domain):
        return []
    return [pr for pr in rule.step(p, None, domain) if equivalent(pr.expr, q)]
