"""Run an algorithm for real, record every executed line, and resolve what each
view should show at every step. The browser only draws the result.

Step rule: one step per executed statement line (def/else/blank/comment lines
produce no step). The state shown for a step is the state AFTER that line ran.
"""
import ast
import copy
import inspect
import sys
import textwrap
import time
from collections import deque

from .explain import explain_step
from .safe_eval import evaluate, fmt, render
from .spec import clean_inputs
from .techniques import TECHNIQUES

MAX_STEPS = 1500
_KEEP = (type(None), bool, int, float, str, list, tuple, dict, set, frozenset, deque)


class _Stop(Exception):
    pass


_ACTIVE = [None]            # the tracer of the run in progress (pasted code's print() writes into it)


# ---------------------------------------------------------------- source

def _structure(fn, first):
    """Statement text, AST nodes, loop bodies and if bodies, keyed by display line."""
    stmts, nodes, loops, ifs = {}, {}, {}, {}
    for node in ast.walk(fn):
        if isinstance(node, ast.stmt) and node is not fn:
            nodes[node.lineno - first + 1] = node
        if isinstance(node, (ast.For, ast.While)):
            loops[node.lineno - first + 1] = (node.body[0].lineno - first + 1, node.body[-1].end_lineno - first + 1)
        if isinstance(node, ast.If):
            ifs[node.lineno - first + 1] = (node.body[0].lineno - first + 1, node.body[-1].end_lineno - first + 1)
    return nodes, loops, ifs


def source_info(func):
    """Body lines (dedented, no `def` line) and which of them are statements."""
    lines, start = inspect.getsourcelines(func)
    src = textwrap.dedent("".join(lines))
    fn = ast.parse(src).body[0]
    first = fn.body[0].lineno
    body = textwrap.dedent("\n".join(src.splitlines()[first - 1:])).splitlines()
    nodes, loops, ifs = _structure(fn, first)
    stmts = {ln: body[ln - 1].strip() for ln in nodes}
    return dict(start=start, first=first, body=body, stmts=stmts, nodes=nodes, loops=loops, ifs=ifs,
                codes={func.__code__}, offset=start + first - 2)


# ---------------------------------------------------------------- tracing

class _Tracer:
    def __init__(self, codes, offset, max_steps, time_limit=None, resume=False):
        self.codes, self.offset, self.max, self.resume = codes, offset, max_steps, resume
        self.steps, self.pending, self.depth = [], None, -1
        self.serial, self.fids, self.starts = 0, {}, {}   # one id per call, so recursion frames stay apart
        self.t0, self.limit, self.timed_out = time.time(), time_limit, False
        self.skipped = set()                               # names of values we cannot draw
        self.outer = {}                                    # fid -> variables of the calling frames at call time
        self.prints = []                                   # (step index, text)
        self.calling = None                                # (callee name, its arguments) while a call starts

    def snap(self, frame):
        out = {}
        for k, v in frame.f_locals.items():
            if k.startswith("_") or k == "self":
                continue
            if isinstance(v, _KEEP):
                out[k] = copy.deepcopy(v)
            elif not callable(v) and not type(v).__module__.startswith(("random", "builtins")):
                self.skipped.add(f"{k} ({type(v).__name__})")
        return out

    def finalize(self):
        if self.pending is None:
            return
        line, frame, depth, fid, *rest = self.pending
        self.pending = None
        if len(self.steps) >= self.max:
            raise _Stop()
        self.steps.append(dict(line=line, vars=self.snap(frame), depth=depth, fid=fid,
                               known=frame.f_code.co_varnames, ret=rest[0] if rest else None,
                               calls=self.calling))
        self.calling = None

    def global_trace(self, frame, event, arg):
        if frame.f_code not in self.codes:
            return None
        start = self.snap(frame)
        self.calling = (frame.f_code.co_name, start)
        self.finalize()                 # the caller's line: state at the moment of the call
        self.calling = None
        self.depth += 1
        self.serial += 1
        self.fids[id(frame)] = self.serial
        self.starts[self.serial] = start
        parent = self.fids.get(id(frame.f_back)) if frame.f_back is not None else None
        if parent is not None:
            self.outer[self.serial] = {**self.outer.get(parent, {}), **self.snap(frame.f_back)}
        return self.local_trace

    def local_trace(self, frame, event, arg):
        if event == "line":
            if self.limit and time.time() - self.t0 > self.limit:
                self.timed_out = True
                raise _Stop()
            self.finalize()
            self.pending = (frame.f_lineno - self.offset, frame, self.depth, self.fids[id(frame)])
        elif event == "return":
            self.finalize()
            self.depth -= 1
            back = frame.f_back
            if self.resume and self.depth >= 0 and back is not None and id(back) in self.fids:
                # the caller's line is not finished: record it again, now that the call has returned
                self.pending = (back.f_lineno - self.offset, back, self.depth, self.fids[id(back)],
                                (frame.f_code.co_name, copy.deepcopy(arg)))
        return self.local_trace


def _run(codes, offset, func, args, max_steps, time_limit=None, resume=False):
    tr = _Tracer(codes, offset, max_steps, time_limit, resume)
    old = sys.gettrace()
    _ACTIVE[0] = tr
    sys.settrace(tr.global_trace)
    ret, truncated, error = None, False, None
    try:
        ret = func(*args)
    except _Stop:
        truncated = True
    except Exception as e:              # a bug in the algorithm: report it, never hide it
        error = f"{type(e).__name__}: {e}"
    finally:
        sys.settrace(old)
        _ACTIVE[0] = None
    return tr, ret, truncated, error


# ---------------------------------------------------------------- resolving views

def tj(x):
    """Plain JSON-friendly copy (tuples/deques -> lists, sets -> sorted lists, dicts -> pairs)."""
    if isinstance(x, (list, tuple, deque)):
        return [tj(i) for i in x]
    if isinstance(x, (set, frozenset)):
        try:
            return [tj(i) for i in sorted(x)]
        except TypeError:
            return [tj(i) for i in x]
    if isinstance(x, dict):
        return [[tj(k), tj(v)] for k, v in x.items()]
    return x


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _ints(v):
    if _is_int(v):
        return [v]
    if isinstance(v, (list, tuple)):
        return [x for x in v if _is_int(x)]
    return []


def _try(expr, ns, known):
    try:
        return evaluate(expr, ns, known)
    except Exception:
        return None


def _seq(ns, name):
    d = ns.get(name)
    return list(d) if isinstance(d, (list, tuple, deque, str)) else []


def _marks(v, ns, known, n):
    return [{"idx": i, "role": role} for e, role in v["mark"]
            for i in _ints(_try(e, ns, known)) if 0 <= i < n]


def _pointers(v, ns, known, n):
    out = []
    for label, e in v["pointers"].items():
        i = _try(e, ns, known)
        if _is_int(i) and 0 <= i < n:
            out.append({"label": label, "idx": i})
    return out


def r_array(v, ns, known, st):
    cells = _seq(ns, v["data"])
    n = len(cells)
    wins = []
    for wi, w in enumerate(v["windows"]):
        lft, rgt = _try(w["left"], ns, known), _try(w["right"], ns, known)
        if not (_is_int(lft) and _is_int(rgt) and 0 <= lft <= rgt < n):
            st[wi] = None
            continue
        prev, event = st.get(wi), None
        if prev:
            pl, pr = prev
            if lft == pl and rgt > pr:
                event = "expand"
            elif lft > pl and rgt == pr:
                event = "shrink"
            elif lft > pl and rgt > pr:
                event = "slide"
        st[wi] = (lft, rgt)
        metric = None
        if w["metric"]:
            m = _try(w["metric"][1], ns, known)
            metric = {"label": w["metric"][0], "value": "–" if m is None else fmt(m)}
        wins.append(dict(name=w["name"], left=lft, right=rgt, role=w["role"],
                         metric=metric, event=event))
    labels = []
    if v["cell_label"]:
        try:
            labels = [render(v["cell_label"], {**ns, "idx": i}, known) if i >= v["label_from"] else ""
                      for i in range(n)]
        except Exception:
            labels = []
    return dict(cells=tj(cells), pointers=_pointers(v, ns, known, n),
                marks=_marks(v, ns, known, n), windows=wins, labels=labels)


def r_cards(v, ns, known, st):
    items = []
    for label, expr, color in v["items"]:
        if expr.startswith("t:"):
            try:
                val = render(expr[2:], ns, known)
            except Exception:
                val = "–"
        else:
            x = _try(expr, ns, known)
            val = "–" if x is None else fmt(x)
        items.append(dict(label=label, value=val, color=color,
                          changed=st.get(label) not in (None, val)))
        st[label] = val
    return dict(items=items)


def r_map(v, ns, known, st):
    data = ns.get(v["data"])
    is_map = v["kind"] == "map"
    if not isinstance(data, dict if is_map else (set, frozenset)):
        return dict(entries=[], lookup=None)
    prev = st.get("prev")
    entries = []
    keys = list(data) if is_map else sorted(data, key=lambda k: (str(type(k)), k))
    cur = _try(v["current"], ns, known) if v["current"] else None
    for k in keys:
        tag = None
        if prev is not None:
            if k not in prev:
                tag = "inserted"
            elif is_map and prev[k] != data[k]:
                tag = "updated"
        entries.append(dict(k=tj(k), v=tj(data[k]) if is_map else None, tag=tag,
                            cur=cur is not None and k == cur))
    if prev is not None:
        for k in prev:
            if k not in data:
                entries.append(dict(k=tj(k), v=tj(prev[k]) if is_map else None,
                                    tag="removed", cur=False))
    lookup = None
    if v["lookup"]:
        key = _try(v["lookup"], ns, known)
        if key is not None and not isinstance(key, (list, dict, set)):
            lookup = dict(key=tj(key), hit=key in data)
    st["prev"] = dict(data) if is_map else set(data)
    return dict(entries=entries, lookup=lookup)


def r_seq(v, ns, known, st):
    out = []
    for x in _seq(ns, v["data"]):
        try:
            out.append(render(v["fmt"], {**ns, "x": x}, known))
        except Exception:
            out.append(fmt(x))
    return dict(items=out)


def r_bits(v, ns, known, st):
    rows, mask = [], (1 << v["width"]) - 1
    for label, e in v["rows"]:
        x = _try(e, ns, known)
        ok = _is_int(x) and x >= 0
        rows.append(dict(label=label, value=x if ok else None,
                         bits=format(x & mask, f"0{v['width']}b") if ok else None))
    return dict(rows=rows)


def r_intervals(v, ns, known, st):
    items = [tj(x) for x in _seq(ns, v["data"])]
    p = _try(v["pointer"], ns, known) if v["pointer"] else None
    return dict(items=items, pointer=p if _is_int(p) else None,
                marks=_marks(v, ns, known, len(items)))


def r_heaptree(v, ns, known, st):
    cells = _seq(ns, v["data"])
    n = len(cells)
    labels = []
    if v["ranges"] and n > 1:
        leaves = n // 2
        for i in range(n):
            if i == 0:
                labels.append("")
                continue
            d = i.bit_length() - 1
            w = max(leaves >> d, 1)
            lo = (i - (1 << d)) * w
            labels.append(f"[{lo}..{lo + w - 1}]")
    return dict(cells=tj(cells), pointers=_pointers(v, ns, known, n),
                marks=_marks(v, ns, known, n), labels=labels)


def r_table(v, ns, known, st):
    rows = [tj(r) for r in _seq(ns, v["data"])]
    marks = []
    for e, role in v["mark"]:
        val = _try(e, ns, known)
        pairs = [val] if isinstance(val, tuple) and len(val) == 2 and all(_is_int(a) for a in val) \
            else (val if isinstance(val, list) else [])
        for p in pairs:
            if isinstance(p, tuple) and len(p) == 2 and all(_is_int(a) for a in p):
                marks.append(dict(r=p[0], c=p[1], role=role))
    return dict(rows=rows, marks=marks)


def r_chips(v, ns, known, st):
    items = [tj(x) for x in _seq(ns, v["data"])]
    return dict(items=items, marks=_marks(v, ns, known, len(items)))


def r_console(v, ns, known, st):
    return dict(lines=list(ns.get("__out__", [])))


_RESOLVERS = dict(console=r_console, array=r_array, cards=r_cards, map=r_map, seq=r_seq, bits=r_bits,
                  intervals=r_intervals, heaptree=r_heaptree, table=r_table, chips=r_chips)
_STATIC_KEYS = ("type", "title", "kind", "width", "row_label")


# ---------------------------------------------------------------- assembling a trace

def _authored_message(narrate, info, step, ns, known, warnings):
    text = info["body"][step["line"] - 1].strip()
    t = narrate.get(text)
    if t is None:
        warnings.append(f"line {step['line']}: no narration for `{text}`")
        return f"Run `{text}`."
    try:
        if isinstance(t, dict):
            t = t["then"] if evaluate(t["if"], ns, known) else t["else"]
        return render(t, ns, known)
    except Exception as e:
        warnings.append(f"line {step['line']}: narration error ({type(e).__name__}: {e})")
        return f"Run `{text}`."


def assemble_steps(raw_steps, starts, info, views, narrate, warnings, outer=None, prints=None):
    """Resolve views, messages and detail lines for every recorded step.

    narrate=None means pasted code: the sentence is generated from the line itself."""
    steps, prev_vars, prev_by_fid = [], None, {}
    outer, prints, iters = outer or {}, prints or [], {}
    state = [dict() for _ in views]
    nxt, seen_line = {}, {}
    for i in range(len(raw_steps) - 1, -1, -1):           # next line executed in the same call
        nxt[i] = seen_line.get(raw_steps[i]["fid"])
        seen_line[raw_steps[i]["fid"]] = raw_steps[i]["line"]
    for i, s in enumerate(raw_steps):
        vars_, line, known = s["vars"], s["line"], frozenset(s["known"])
        changed = [k for k in vars_ if prev_vars is None or k not in prev_vars or prev_vars[k] != vars_[k]]
        looping = taken = None
        if line in info["loops"]:
            a, b = info["loops"][line]
            looping = nxt[i] is not None and a <= nxt[i] <= b
        if line in info["ifs"]:
            a, b = info["ifs"][line]
            taken = nxt[i] is not None and a <= nxt[i] <= b
        node = info["nodes"].get(line)
        if looping is not None and isinstance(node, ast.For):       # which element a for-each loop is on
            it = iters.setdefault(s["fid"], {})
            it[line] = (0 if it.get(line) is None else it[line] + 1) if looping else None
        outer_vars = {k: v for k, v in outer.get(s["fid"], {}).items() if k not in known}
        shown = {**outer_vars, **vars_}
        out_lines = [t for idx, t in prints if idx <= i]
        ns = {**shown, "depth": s["depth"], "changed": changed, "looping": looping, "__out__": out_lines,
              **{f"_it{ln}": v for ln, v in iters.get(s["fid"], {}).items()}}
        resolved = [_RESOLVERS[v["type"]](v, ns, known, state[k]) for k, v in enumerate(views)]
        before = {**outer_vars, **prev_by_fid.get(s["fid"], starts.get(s["fid"], {}))}
        auto, detail = (explain_step(node, before, shown, looping, taken, known) if node is not None
                        else (f"Run line {line}.", []))
        if s.get("calls") and narrate is None:                      # the caller's line, at the moment of the call
            name, argvars = s["calls"]
            shown_args = ", ".join(fmt(v) for k, v in argvars.items() if k != "self")
            auto = f"Call `{name}({shown_args})`. Its own steps come next, then control returns to this line."
            detail = [f"{k} = {fmt(v)}" for k, v in argvars.items() if k != "self"][:4]
        if s.get("ret") is not None and narrate is None:            # this is the caller's line after a call returned
            name, value = s["ret"]
            detail = [f"{name}(...) returned {fmt(value)}"] + detail
            auto = f"Back from `{name}`, it returned {fmt(value)}. " + auto
            message_override = auto
        here = [t for idx, t in prints if idx == i]
        if here:
            detail = detail + ["prints: " + " | ".join(here)]
            if narrate is None and isinstance(node, ast.Expr) and not s.get("ret"):
                auto = f"Print {' | '.join(here)}."
        message = auto if narrate is None else _authored_message(narrate, info, s, ns, known, warnings)
        steps.append(dict(n=i + 1, line=line, depth=s["depth"], message=message, detail=detail, v=resolved))
        prev_vars = vars_
        prev_by_fid[s["fid"]] = vars_
    return steps


def build_trace(spec, raw_inputs, max_steps=MAX_STEPS):
    """Return the full trace dict (JSON-serialisable). Raises ValueError for bad input."""
    from .explanations import EXPLAIN
    inputs, err = clean_inputs(spec, raw_inputs)
    if err:
        raise ValueError(err)
    info = source_info(spec.func)
    args = [copy.deepcopy(inputs[p.name]) for p in spec.params]
    tr, ret, truncated, error = _run(info["codes"], info["offset"], spec.func, args, max_steps)
    warnings = []
    steps = assemble_steps(tr.steps, tr.starts, info, spec.views, spec.narrate, warnings)
    tech = TECHNIQUES[spec.technique]
    result = None
    if error is None and not truncated:
        result = spec.result(ret, inputs) if spec.result else fmt(ret)
    return dict(
        meta=dict(id=spec.id, title=spec.title, subtitle=spec.subtitle, time=spec.time,
                  space=spec.space, note=spec.note, overview=EXPLAIN.get(spec.id),
                  technique=dict(n=spec.technique, **{k: tech[k] for k in ("name", "signal", "idea", "mistake")})),
        code=info["body"],
        input={k: tj(v) for k, v in inputs.items()},
        views=[{k: v[k] for k in _STATIC_KEYS if k in v} for v in spec.views],
        steps=steps, result=result, truncated=truncated, error=error, warnings=warnings,
        return_value=tj(ret),
    )
