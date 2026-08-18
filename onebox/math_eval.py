from __future__ import annotations

import ast
import math
import operator
import re
from typing import Any

from onebox.model import Field, Hit

_ALLOWED_BIN: dict[type, Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_ALLOWED_UNARY: dict[type, Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_FUNCS: dict[str, Any] = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "atan2": math.atan2,
    "abs": abs,
    "fabs": math.fabs,
    "log": math.log,
    "ln": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "exp": math.exp,
    "floor": math.floor,
    "ceil": math.ceil,
    "round": round,
    "min": min,
    "max": max,
    "pow": pow,
    "hypot": math.hypot,
    "degrees": math.degrees,
    "radians": math.radians,
}
_NAMES: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau,
}

_PERCENT_OF = re.compile(
    r"^\s*([+-]?(?:\d+\.?\d*|\.\d+))\s*%\s*(?:of)\s*([+-]?(?:\d+\.?\d*|\.\d+))\s*$",
    re.I,
)
_MATHISH = re.compile(
    r"[\d)]\s*[+\-*/^%×÷]|\b(?:sqrt|sin|cos|tan|log|ln|pi|abs|floor|ceil)\b|[0-9]\s*\(",
    re.I,
)


def looks_like_math(text: str) -> bool:
    s = text.strip()
    if not s or len(s) > 500:
        return False
    if _PERCENT_OF.match(s):
        return True
    if re.fullmatch(r"[+-]?(?:\d+\.?\d*|\.\d+)", s):
        return False
    return bool(_MATHISH.search(s)) and not re.search(r"https?://|@", s)


def _prep(expr: str) -> str:
    s = expr.strip()
    s = s.replace("×", "*").replace("÷", "/").replace("−", "-")
    s = re.sub(r"(\d)\s*%(?!\s*(?:of|\d))", r"(\1/100)", s)
    s = s.replace("^", "**")
    s = re.sub(r"(\d)\s*\(", r"\1*(", s)
    s = re.sub(r"\)\s*(\d)", r")*\1", s)
    s = re.sub(r"\)\s*\(", r")*(", s)
    s = re.sub(r"(\d)\s*(pi|e|tau)\b", r"\1*\2", s, flags=re.I)
    return s


def _eval_node(node: ast.AST) -> float | int:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BIN:
        return _ALLOWED_BIN[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
        return _ALLOWED_UNARY[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = _FUNCS.get(node.func.id.lower())
        if fn is None:
            raise ValueError(f"unknown function: {node.func.id}")
        args = [_eval_node(a) for a in node.args]
        if node.keywords:
            raise ValueError("keyword args not allowed")
        return fn(*args)
    if isinstance(node, ast.Name):
        key = node.id.lower()
        if key in _NAMES:
            return _NAMES[key]
        raise ValueError(f"unknown name: {node.id}")
    raise ValueError(f"unsupported expression: {type(node).__name__}")


def eval_math(text: str) -> float | int:
    m = _PERCENT_OF.match(text.strip())
    if m:
        return (float(m.group(1)) / 100.0) * float(m.group(2))
    tree = ast.parse(_prep(text), mode="eval")
    value = _eval_node(tree)
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        return int(value)
    return value


def detect_math(text: str) -> Hit | None:
    if not looks_like_math(text):
        return None
    try:
        value = eval_math(text)
    except (ValueError, SyntaxError, TypeError, ZeroDivisionError, OverflowError, ArithmeticError):
        return None
    rendered = _format_number(value)
    return Hit(
        kind="math",
        title="Math",
        confidence=0.9,
        copy=rendered,
        summary=rendered,
        fields=[
            Field("Expression", text.strip(), copy=False),
            Field("Result", rendered),
        ],
    )


def _format_number(value: float | int) -> str:
    if isinstance(value, int) or (isinstance(value, float) and value.is_integer()):
        return str(int(value))
    s = f"{value:.12g}"
    return s
