"""W01 smoke test：確認環境能匯入核心套件，並能解析與驗證 x+x = 2x。"""
import sys

import sympy as sp


def test_python_version():
    assert sys.version_info[:2] == (3, 12)


def test_core_packages_import():
    import hypothesis  # noqa: F401
    import pydantic  # noqa: F401
    import pytest  # noqa: F401


def test_parse_keeps_original_structure():
    expr = sp.parse_expr("x+x", evaluate=False)
    # 未化簡：保留兩個 x，診斷需要原始結構
    assert len(expr.args) == 2


def test_x_plus_x_equals_2x():
    x = sp.Symbol("x")
    expr = sp.parse_expr("x+x", evaluate=False)
    assert sp.simplify(expr - 2 * x) == 0
