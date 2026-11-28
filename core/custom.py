"""Trace code the user pasted: a function, a LeetCode-style class, or a loose script.

It is run for real, the data structures it uses are detected automatically (arrays, strings,
hash maps, sets, stacks, queues, matrices, sliding windows, pointers, printed output) and every
line is explained from its actual values.

The pasted code runs on this computer with a limited set of builtins and imports. It is not a
security sandbox: only paste code you trust."""
import ast
import builtins
import copy
import functools
import inspect
import sys
import types
import typing
from collections import Counter

from . import engine
from . import views as V
from .engine import MAX_STEPS, _run, _structure, assemble_steps, tj
from .safe_eval import fmt

MAX_CHARS = 6000
MAX_ELEMENTS = 80


def time_limit_for(platform):
    """Seconds a pasted program may run. The browser build (Pyodide, platform 'emscripten') is several times slower."""
    return 12.0 if platform == "emscripten" else 4.0


TIME_LIMIT = time_limit_for(sys.platform)
MAX_PRINTS = 200
SCRIPT = "Whole script (run everything)"
ALLOWED_MODULES = {"collections", "heapq", "math", "bisect", "itertools", "functools", "string",
                   "random", "operator", "typing"}
_NAMES = ("abs all any bool chr dict divmod enumerate filter float frozenset int isinstance len list map "
          "max min ord pow range repr reversed round set slice sorted str sum tuple zip iter next object "
          "Exception ValueError IndexError KeyError TypeError StopIteration ZeroDivisionError "
          "AssertionError RuntimeError NotImplementedError").split()
WINDOW_PAIRS = [("left", "right"), ("l", "r"), ("lo", "hi"), ("low", "high"), ("start", "end"), ("begin", "end")]
COLORS = ["blue", "gold", "amber", "purple", "green", "red", "grey", "grey"]


def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    if name.split(".")[0] not in ALLOWED_MODULES:
        raise ImportError(f"'{name}' cannot be imported here. Allowed: {', '.join(sorted(ALLOWED_MODULES))}.")
    return builtins.__import__(name, globals, locals, fromlist, level)


def _print(*args, sep=" ", end="\n", **_):
    tr = engine._ACTIVE[0]
    if tr is not None and len(tr.prints) < MAX_PRINTS:
        text = (sep.join(str(a) for a in args))[:200]
        tr.prints.append((len(tr.steps), text))


def _input(*_):
    raise ValueError("input() is not available on this page. Put the values in the code instead, "
                     "for example a = [1, 2, 3].")


def _environment():
    b = {n: getattr(builtins, n) for n in _NAMES}
    b.update(__import__=_safe_import, __build_class__=builtins.__build_class__, __name__="__main__",
             print=_print, input=_input)
    env = {"__builtins__": b, "__name__": "__main__"}
    for n in typing.__all__:                      # LeetCode style: List[int], Optional[...] without an import
        if hasattr(typing, n):
            env.setdefault(n, getattr(typing, n))
    return env


# ------------------------------------------------------------------ reading the source

def _is_code(node):
    skip = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom, ast.Pass)
    return not isinstance(node, skip) and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))


def analyze(source: str):
    """List what can be run: [{'label', 'name', 'cls', 'kind', 'params': [(name, default_text|None)]}]."""
    if not source.strip():
        raise ValueError("Paste some Python code first.")
    if len(source) > MAX_CHARS:
        raise ValueError(f"Keep the code under {MAX_CHARS} characters.")
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        raise ValueError(f"Syntax error on line {e.lineno}: {e.msg}") from None
    entries = []
    if any(_is_code(n) for n in tree.body):
        entries.append(dict(label=SCRIPT, name="", cls=None, kind="script", params=[], node=None))

    def params(fn, skip_self):
        a = fn.args
        pos = a.posonlyargs + a.args
        defaults = [None] * (len(pos) - len(a.defaults)) + [ast.unparse(d) for d in a.defaults]
        out = list(zip([p.arg for p in pos], defaults))
        return out[1:] if skip_self and out else out

    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            entries.append(dict(label=node.name, name=node.name, cls=None, kind="func",
                                params=params(node, False), node=node))
        elif isinstance(node, ast.ClassDef):
            for sub in node.body:
                if isinstance(sub, ast.FunctionDef) and not sub.name.startswith("__"):
                    entries.append(dict(label=f"{node.name}.{sub.name}", name=sub.name, cls=node.name, kind="func",
                                        params=params(sub, True), node=sub))
    if not entries:
        raise ValueError("There is nothing to run. Paste a function or some code (for example a loop).")
    return entries


def _count(v):
    if isinstance(v, (list, tuple, set, frozenset)):
        return sum(_count(x) for x in v) + 1
    if isinstance(v, dict):
        return sum(_count(k) + _count(x) for k, x in v.items()) + 1
    return 1


def parse_args(entry, texts):
    kwargs = {}
    for name, default in entry["params"]:
        text = (texts.get(name) or "").strip()
        if not text:
            if default is None:
                raise ValueError(f"Give a value for `{name}`, for example [1, 2, 3] or 5.")
            continue
        try:
            kwargs[name] = ast.literal_eval(text)
        except Exception:
            raise ValueError(f"`{name}`: write a Python value such as [1, 2, 3], 5, 'abc' or {{'a': 1}}.") from None
        if _count(kwargs[name]) > MAX_ELEMENTS:
            raise ValueError(f"`{name}` is too big. Use at most {MAX_ELEMENTS} values so the picture stays readable.")
    return kwargs


# ------------------------------------------------------------------ choosing what to draw

def _flat(x):
    return x is None or isinstance(x, (bool, int, float, str))


def _kind(v):
    if _flat(v) and not isinstance(v, str):
        return "scalar"
    if isinstance(v, str):
        return "str"
    if isinstance(v, dict):
        return "dict"
    if isinstance(v, (set, frozenset)):
        return "set"
    if type(v).__name__ == "deque":
        return "deque"
    if isinstance(v, (list, tuple)):
        if all(_flat(x) for x in v):
            return "seq"
        if all(isinstance(x, (list, tuple)) for x in v):
            widths = {len(x) for x in v}
            if len(widths) == 1 and all(_flat(y) for x in v for y in x):
                return "matrix"
        return "chips"
    return "other"


def _simple_expr(node):
    return all(isinstance(n, (ast.Name, ast.Constant, ast.BinOp, ast.Subscript, ast.Load, ast.operator,
                              ast.Add, ast.Sub, ast.Mult, ast.UnaryOp, ast.USub)) for n in ast.walk(node))


def _first_name(target):
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Tuple) and target.elts and isinstance(target.elts[0], ast.Name):
        return target.elts[0].id
    return None


def _usage(fn_node, shift):
    """Index names per array, `x in container` lookups, matrix cells, and what each for-loop walks over."""
    index, lookups, cells, foreach, walkers = {}, {}, {}, {}, {}
    for n in ast.walk(fn_node):
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name):
            s = n.slice
            expr = None
            if isinstance(s, ast.Name):
                expr = s.id
            elif isinstance(s, ast.BinOp) and isinstance(s.left, ast.Name) and isinstance(s.right, ast.Constant) \
                    and isinstance(s.op, (ast.Add, ast.Sub)):
                expr = ast.unparse(s)
            if expr:
                index.setdefault(n.value.id, [])
                if expr not in index[n.value.id]:
                    index[n.value.id].append(expr)
            if _simple_expr(s) and not isinstance(s, ast.Slice):
                lookups.setdefault(n.value.id, ast.unparse(s))
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Subscript) and isinstance(n.value.value, ast.Name):
            a, b = n.value.slice, n.slice
            if isinstance(a, ast.Name) and isinstance(b, ast.Name):
                cells.setdefault(n.value.value.id, f"({a.id}, {b.id})")
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], (ast.In, ast.NotIn)) \
                and isinstance(n.comparators[0], ast.Name) and _simple_expr(n.left):
            lookups.setdefault(n.comparators[0].id, ast.unparse(n.left))
        if isinstance(n, ast.For):
            line, it = n.lineno - shift, n.iter
            if isinstance(it, ast.Name):                                   # for x in arr
                label = _first_name(n.target)
                foreach.setdefault(it.id, []).append((label, f"_it{line}"))
                walkers.setdefault(it.id, label)
            elif isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "enumerate" \
                    and it.args and isinstance(it.args[0], ast.Name) and _first_name(n.target):   # for i, x in enumerate(arr)
                foreach.setdefault(it.args[0].id, []).append((_first_name(n.target), _first_name(n.target)))
            elif isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute) and isinstance(it.func.value, ast.Name) \
                    and it.func.attr in ("items", "keys", "values"):       # for k, v in d.items()
                walkers.setdefault(it.func.value.id, _first_name(n.target))
    return index, lookups, cells, foreach, walkers


def auto_views(fn_node, steps, params, shift=0, has_prints=False):
    kinds, order, max_len = {}, [], {}
    for s in steps:
        for k, v in s["vars"].items():
            if k not in kinds:
                kinds[k] = Counter()
                order.append(k)
            if v is not None:
                kinds[k][_kind(v)] += 1
            if isinstance(v, str):
                max_len[k] = max(max_len.get(k, 0), len(v))
    index, lookups, cells, foreach, walkers = _usage(fn_node, shift)
    names = [p for p in params if p in kinds] + [k for k in order if k not in params]
    final = {}
    for k in names:
        c = kinds[k]
        kind = c.most_common(1)[0][0] if c else "scalar"
        if kind == "str":
            as_text_array = max_len.get(k, 0) >= 2 and (k in params or k in index or k in foreach)
            kind = "seq" if as_text_array else "scalar"
        final[k] = kind
    views, notes = [], []
    for k in names:
        kind = final[k]
        low = k.lower()
        if kind in ("seq", "deque"):
            if kind == "deque" or any(w in low for w in ("queue", "dq", "deque")):
                views.append(V.seq(k, kind="deque", fmt="{x}", title=f"{k} (front to back)"))
            elif "stack" in low:
                views.append(V.seq(k, kind="stack", fmt="{x}", title=f"{k} (top first)"))
            else:
                exprs = [e for e in index.get(k, []) if e not in final or final[e] == "scalar"][:5]
                pointers = {e: e for e in exprs}
                for label, expr in foreach.get(k, [])[:2]:
                    if label and label not in pointers:
                        pointers[label] = expr
                windows = []
                for a, b in WINDOW_PAIRS:
                    if a in exprs and b in exprs:
                        windows.append(V.window("window", a, b, metric=("length", f"{b} - {a} + 1")))
                        break
                views.append(V.array(k, pointers=pointers, windows=windows))
        elif kind == "dict":
            views.append(V.mapview(k, title=f"{k} (key → value)", lookup=lookups.get(k), current=walkers.get(k)))
        elif kind == "set":
            views.append(V.setview(k, lookup=lookups.get(k), current=walkers.get(k)))
        elif kind == "matrix":
            width = max((len(x) for s in steps for v in [s["vars"].get(k)] if isinstance(v, (list, tuple)) for x in v),
                        default=0)
            if "interval" in low and width == 2:
                views.append(V.intervals(k))
            else:
                mark = [(cells[k], "current")] if k in cells else []
                views.append(V.table(k, mark=mark, row_label="row "))
        elif kind == "chips":
            views.append(V.chips(k))
        elif kind == "other":
            notes.append(f"`{k}` holds a value type this page cannot draw.")
    if has_prints:
        views.append(V.console())
    scalars = [k for k in names if final[k] == "scalar"]
    items = [(k, k, COLORS[i % len(COLORS)]) for i, k in enumerate(scalars[:8])]
    if steps and max(s["depth"] for s in steps) > 0:
        items.append(("recursion depth", "depth", "purple"))
    if items:
        views.append(V.cards(items))
    if len(scalars) > 8:
        notes.append("Only the first 8 simple variables are shown as cards.")
    return views, notes


# ------------------------------------------------------------------ main entry point

def _nested_codes(code):
    """Code objects of every function defined inside `code` (not comprehensions or class bodies)."""
    out = set()
    for c in code.co_consts:
        if isinstance(c, types.CodeType) and not c.co_name.startswith("<") and c.co_flags & inspect.CO_OPTIMIZED:
            out.add(c)
            out |= _nested_codes(c)
    return out


def build_custom_trace(source, entry_label, arg_texts, problem="", max_steps=min(MAX_STEPS, 1200)):
    """Return a trace dict (same format as built-in algorithms). Raises ValueError for user mistakes."""
    entries = analyze(source)
    entry = next((e for e in entries if e["label"] == entry_label), entries[0])
    kwargs = parse_args(entry, arg_texts)
    env = _environment()
    lines = source.splitlines()
    script = entry["kind"] == "script"
    if script:                                  # a loose script becomes the body of a function
        wrapped = "def __script__():\n" + "\n".join(("    " + ln) if ln.strip() else "" for ln in lines) + "\n"
        first, shift = 2, 1
        run_source = wrapped
    else:
        first, shift = 1, 0
        run_source = source
    try:
        exec(compile(run_source, "<pasted code>", "exec"), env)
    except Exception as e:
        raise ValueError(f"The code failed while loading: {type(e).__name__}: {e}") from None
    if script:
        target = func = env["__script__"]
        fn_node = ast.parse(wrapped).body[0]
        codes = {func.__code__} | _nested_codes(func.__code__)
    else:
        if entry["cls"]:
            try:
                target = getattr(env[entry["cls"]](), entry["name"])
            except Exception as e:
                raise ValueError(f"Could not create `{entry['cls']}()`: {type(e).__name__}: {e}") from None
            func = target.__func__
        else:
            target = func = env[entry["name"]]
        fn_node = entry["node"]
        codes = {func.__code__}

    nodes, loops, ifs = _structure(fn_node, first)
    cover = {}                                  # any line inside a simple statement -> that statement
    for n in ast.walk(fn_node):
        if isinstance(n, ast.stmt) and n is not fn_node and not isinstance(n, (ast.If, ast.For, ast.While, ast.Try, ast.With)):
            for ln in range(n.lineno, (n.end_lineno or n.lineno) + 1):
                cover.setdefault(ln - shift, n)
    for ln, n in cover.items():
        nodes.setdefault(ln, n)
    info = dict(body=lines, nodes=nodes, loops=loops, ifs=ifs, stmts={ln: lines[ln - 1].strip() for ln in nodes if 0 < ln <= len(lines)})

    tr, ret, truncated, error = _run(codes, shift, functools.partial(target, **copy.deepcopy(kwargs)),
                                     [], max_steps, TIME_LIMIT, resume=True)
    if error and tr.steps:
        error += f" (on line {tr.steps[-1]['line']})"
    views, notes = auto_views(fn_node, tr.steps, [p for p, _ in entry["params"]], shift, bool(tr.prints))
    if truncated:
        notes.append("The code ran for too many steps or too long, so the trace was stopped here. Try a smaller input.")
    notes += [f"Not drawn: `{s}`." for s in sorted(tr.skipped)]
    warnings = []
    steps = assemble_steps(tr.steps, tr.starts, info, views, None, warnings, outer=tr.outer, prints=tr.prints)
    result = None if (error or truncated) else ("Script finished" if script else f"Returned {fmt(ret)}")
    return dict(
        meta=dict(id="custom", title=("Your script" if script else entry["label"]),
                  subtitle="Your code, traced line by line", time="", space="", note="",
                  overview=dict(problem=problem.strip() or "Your own code, traced line by line with the real values.",
                                idea="", steps=[], why=""),
                  technique=None, custom=True),
        code=lines, input={k: tj(v) for k, v in kwargs.items()},
        views=[{k: v[k] for k in ("type", "title", "kind", "width", "row_label") if k in v} for v in views],
        steps=steps, result=result, truncated=truncated, error=error, warnings=warnings, notes=notes,
        return_value=tj(ret), output=[t for _, t in tr.prints],
    )
