"""Explain any executed line from the real values: what was evaluated, with which numbers,
what the answer was, and what changed. Works for built-in algorithms and pasted code alike."""
import ast
import copy

from .safe_eval import evaluate, fmt

_MISSING = object()
_OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "×", ast.FloorDiv: "//", ast.Mod: "%", ast.Pow: "**",
        ast.BitAnd: "&", ast.BitOr: "|", ast.BitXor: "^", ast.LShift: "<<", ast.RShift: ">>", ast.Div: "/"}


def _scalar(v):
    return v is None or isinstance(v, (bool, int, float, str))


def _try(src_or_node, ns, known):
    try:
        text = src_or_node if isinstance(src_or_node, str) else ast.unparse(src_or_node)
        return evaluate(text, ns, known)
    except Exception:
        return _MISSING


class _Sub(ast.NodeTransformer):
    """Replace variables, subscripts and simple calls by their current values."""

    def __init__(self, ns, known):
        self.ns, self.known = ns, known

    def _const(self, node, v):
        return ast.copy_location(ast.Constant(v), node)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load) and node.id in self.ns and _scalar(self.ns[node.id]):
            return self._const(node, self.ns[node.id])
        return node

    def visit_Subscript(self, node):
        v = _try(node, self.ns, self.known)
        if v is not _MISSING and _scalar(v):
            return self._const(node, v)
        return self.generic_visit(node)

    def visit_Call(self, node):
        node.args = [self.visit(a) for a in node.args]
        if getattr(node, "_top", False):
            return node                                   # show max(1, -2 + 1) rather than collapsing it to 1
        v = _try(node, self.ns, self.known)
        if v is not _MISSING and _scalar(v):              # nested call such as len(nums): show its value
            return self._const(node, v)
        return node


def _substituted(node, ns, known):
    try:
        node = copy.deepcopy(node)
        if isinstance(node, ast.Call):
            node._top = True
        return ast.unparse(_Sub(ns, known).visit(node))
    except Exception:
        return None


def _eval_line(node, ns, known):
    """'expr  →  expr with values  →  result' (parts that add nothing are dropped)."""
    if isinstance(node, (ast.Name, ast.Constant)):
        return None, _try(node, ns, known)
    src = ast.unparse(node)
    sub = _substituted(node, ns, known)
    val = _try(node, ns, known)
    parts = [src]
    if sub and sub != src:
        parts.append(sub)
    if val is not _MISSING and fmt(val) != parts[-1]:
        parts.append(fmt(val))
    return "  →  ".join(parts) if len(parts) > 1 else None, val


# ------------------------------------------------------------------ what changed

def diff_vars(before, after, limit=4):
    out = []
    for name, a in after.items():
        if name.startswith("_"):
            continue
        b = before.get(name, _MISSING)
        if b is not _MISSING and b == a:
            continue
        if b is _MISSING:
            out.append(f"{name} = {fmt(a)}")
        elif isinstance(a, list) and isinstance(b, list):
            if len(a) == len(b):
                idx = [i for i in range(len(a)) if a[i] != b[i]]
                out += [f"{name}[{i}]: {fmt(b[i])} → {fmt(a[i])}" for i in idx[:3]]
                if len(idx) > 3:
                    out.append(f"{name}: {len(idx)} positions changed")
            elif len(a) == len(b) + 1 and a[:-1] == b:
                out.append(f"added {fmt(a[-1])} to {name}  →  {fmt(a)}")
            elif len(a) == len(b) - 1 and a == b[:-1]:
                out.append(f"removed {fmt(b[-1])} from {name}  →  {fmt(a)}")
            else:
                out.append(f"{name}: {fmt(b)} → {fmt(a)}")
        elif isinstance(a, dict) and isinstance(b, dict):
            for k in a:
                if k not in b:
                    out.append(f"{name}[{fmt(k)}] = {fmt(a[k])}  (new key)")
                elif a[k] != b[k]:
                    out.append(f"{name}[{fmt(k)}]: {fmt(b[k])} → {fmt(a[k])}")
            out += [f"removed key {fmt(k)} from {name}" for k in b if k not in a]
        elif isinstance(a, (set, frozenset)) and isinstance(b, (set, frozenset)):
            out += [f"added {fmt(x)} to {name}" for x in sorted(a - b, key=str)]
            out += [f"removed {fmt(x)} from {name}" for x in sorted(b - a, key=str)]
        else:
            out.append(f"{name}: {fmt(b)} → {fmt(a)}")
    return out[:limit]


# ------------------------------------------------------------------ per statement

def explain_step(node, before, after, looping, taken, known):
    """Return (sentence, detail_lines) for one executed statement."""
    detail, sentence = [], None
    changes = diff_vars(before, after)

    if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        if isinstance(node, ast.AugAssign):
            tgt = copy.deepcopy(node.target)
            tgt.ctx = ast.Load()
            expr = ast.BinOp(left=tgt, op=node.op, right=node.value)
        else:
            expr = node.value
        line, val = (_eval_line(expr, before, known) if expr is not None else (None, _MISSING))
        if line:
            detail.append(line)
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        names = [t.id for t in targets if isinstance(t, ast.Name)]
        # the sentence already states changes to plain variables; keep details for everything else
        detail += [c for c in changes if not any(c.startswith((n + ":", n + " =")) for n in names)]
        if len(names) == len(targets) and len(names) == 1:
            t = names[0]
            old, new = before.get(t, _MISSING), after.get(t)
            sentence = (f"`{t}` is now {fmt(new)}." if old is _MISSING else
                        f"`{t}` changes from {fmt(old)} to {fmt(new)}." if old != new else f"`{t}` stays {fmt(new)}.")
        elif names and len(names) == len(targets):
            sentence = f"{', '.join(f'`{n}`' for n in names)} are now {fmt(after.get(names[-1]))}."
        elif changes:
            sentence = f"Update `{ast.unparse(targets[0])}`: {changes[0]}."
        else:
            sentence = f"Run `{ast.unparse(node)}`. Nothing changed value."
    elif isinstance(node, (ast.If, ast.While)):
        cond = ast.unparse(node.test)
        line, _ = _eval_line(node.test, after, known)
        if line:
            detail.append(line)
        if isinstance(node, ast.If):
            detail.append("True: the block inside runs." if taken else "False: the block inside is skipped.")
            sentence = f"Is `{cond}`? {'Yes, enter the block.' if taken else 'No, skip the block.'}"
        else:
            detail.append("True: run the loop body again." if looping else "False: leave the loop.")
            sentence = f"Is `{cond}`? {'Yes, run the loop body.' if looping else 'No, leave the loop.'}"
    elif isinstance(node, ast.For):
        tsrc, isrc = ast.unparse(node.target), _substituted(node.iter, before, known) or ast.unparse(node.iter)
        names = [n.id for n in ast.walk(node.target) if isinstance(n, ast.Name)]
        vals = ", ".join(f"{n} = {fmt(after.get(n))}" for n in names)
        if looping:
            detail.append(f"for {tsrc} in {isrc}  →  next item: {vals}")
            sentence = f"Take the next item: {vals}."
        else:
            detail.append(f"for {tsrc} in {isrc}  →  no items left")
            sentence = "No items left: the loop ends."
    elif isinstance(node, ast.Return):
        if node.value is None:
            sentence = "Return nothing."
        else:
            line, val = _eval_line(node.value, before, known)
            if line:
                detail.append(line)
            sentence = f"Return {fmt(val)}." if val is not _MISSING else f"Return `{ast.unparse(node.value)}`."
    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        args = ", ".join(a.arg for a in node.args.args)
        sentence = f"Define the function `{node.name}({args})`. Its body runs only when it is called."
    elif isinstance(node, ast.ClassDef):
        sentence = f"Define the class `{node.name}`."
    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        sentence = f"Run `{ast.unparse(node)}`."
    elif isinstance(node, ast.Break):
        sentence = "break: leave the loop now."
    elif isinstance(node, ast.Continue):
        sentence = "continue: skip to the next iteration."
    elif isinstance(node, ast.Pass):
        sentence = "pass: do nothing."
    else:
        detail += changes
        sentence = f"Run `{ast.unparse(node)}`." + (f" {changes[0]}." if changes else "")
    return sentence, detail[:5]
