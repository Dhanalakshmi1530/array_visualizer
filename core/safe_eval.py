"""Small, safe expression evaluator used for narration text and view expressions.

No eval/exec: expressions are parsed with `ast` and only a fixed set of node
types and functions is allowed. Names come from the traced step's variables.
"""
import ast
import operator as op
import re
from functools import lru_cache

_BIN = {
    ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.FloorDiv: op.floordiv,
    ast.Mod: op.mod, ast.Pow: op.pow, ast.Div: op.truediv, ast.BitAnd: op.and_,
    ast.BitOr: op.or_, ast.BitXor: op.xor, ast.LShift: op.lshift, ast.RShift: op.rshift,
}
_UN = {ast.USub: op.neg, ast.UAdd: op.pos, ast.Not: op.not_, ast.Invert: op.invert}
_CMP = {
    ast.Eq: op.eq, ast.NotEq: op.ne, ast.Lt: op.lt, ast.LtE: op.le, ast.Gt: op.gt,
    ast.GtE: op.ge, ast.Is: op.is_, ast.IsNot: op.is_not,
    ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b,
}


def _range(*args):
    return list(range(*[int(a) for a in args])[:2000])


_FUNCS = {
    "len": len, "min": min, "max": max, "abs": abs, "sum": sum, "sorted": sorted,
    "int": int, "list": list, "range": _range,
    "nz": lambda x, d: d if x is None else x,   # nz(x, d): x unless it is None
}


@lru_cache(maxsize=4096)
def _parse(expr):
    return ast.parse(expr.strip(), mode="eval").body


def evaluate(expr, ns, known=frozenset()):
    """Evaluate `expr` with names from `ns`.

    Names in `known` (locals of the traced function that are not assigned yet)
    evaluate to None. Any other unknown name raises NameError (catches typos).
    """
    return _ev(_parse(expr), ns, known)


def _ev(n, ns, known):
    t = type(n)
    if t is ast.Constant:
        return n.value
    if t is ast.Name:
        if n.id in ns:
            return ns[n.id]
        if n.id in known:
            return None
        raise NameError(n.id)
    if t is ast.BinOp:
        f = _BIN.get(type(n.op))
        if f is None:
            raise ValueError("operator not allowed")
        a, b = _ev(n.left, ns, known), _ev(n.right, ns, known)
        if isinstance(n.op, ast.Pow) and (b > 64 or b < 0):
            raise ValueError("exponent out of range")
        if isinstance(n.op, ast.LShift) and b > 64:
            raise ValueError("shift out of range")
        return f(a, b)
    if t is ast.UnaryOp:
        return _UN[type(n.op)](_ev(n.operand, ns, known))
    if t is ast.BoolOp:
        if isinstance(n.op, ast.And):
            val = True
            for v in n.values:
                val = _ev(v, ns, known)
                if not val:
                    return val
            return val
        val = False
        for v in n.values:
            val = _ev(v, ns, known)
            if val:
                return val
        return val
    if t is ast.Compare:
        left = _ev(n.left, ns, known)
        for o, c in zip(n.ops, n.comparators):
            right = _ev(c, ns, known)
            if not _CMP[type(o)](left, right):
                return False
            left = right
        return True
    if t is ast.IfExp:
        return _ev(n.body if _ev(n.test, ns, known) else n.orelse, ns, known)
    if t is ast.Subscript:
        return _ev(n.value, ns, known)[_ev_slice(n.slice, ns, known)]
    if t is ast.Tuple:
        return tuple(_ev(e, ns, known) for e in n.elts)
    if t is ast.List:
        return [_ev(e, ns, known) for e in n.elts]
    if t is ast.Call:
        if not isinstance(n.func, ast.Name) or n.func.id not in _FUNCS or n.keywords:
            raise ValueError("call not allowed")
        return _FUNCS[n.func.id](*[_ev(a, ns, known) for a in n.args])
    raise ValueError(f"unsupported syntax: {t.__name__}")


def _ev_slice(s, ns, known):
    if isinstance(s, ast.Slice):
        g = lambda x: None if x is None else _ev(x, ns, known)
        return slice(g(s.lower), g(s.upper), g(s.step))
    return _ev(s, ns, known)


def fmt(v):
    """Human-friendly text for a value."""
    if v is None:
        return "?"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float):
        return f"{v:g}"
    if isinstance(v, (list, tuple)):
        inner = ", ".join(fmt(x) for x in v)
        return f"[{inner}]" if isinstance(v, list) else f"({inner})"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{fmt(k)}: {fmt(x)}" for k, x in v.items()) + "}"
    if isinstance(v, (set, frozenset)):
        return "{" + ", ".join(fmt(x) for x in sorted(v)) + "}"
    return str(v)


_BRACES = re.compile(r"\{([^{}]+)\}")


def render(template, ns, known=frozenset()):
    """Fill `{expr}` placeholders in a template. Raises on any evaluation error."""
    return _BRACES.sub(lambda m: fmt(evaluate(m.group(1), ns, known)), template)
