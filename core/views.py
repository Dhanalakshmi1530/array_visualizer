"""View descriptions. Specs declare WHAT to show; the engine resolves values per
step in Python and the player only draws the resolved result.

Expressions are strings evaluated by core.safe_eval against the step variables.
Roles: current, compare, match, change, visited, best, discard.
"""


def array(data, title=None, pointers=None, mark=None, windows=None,
          cell_label=None, label_from=0):
    """A row of cells for any list variable (input, prefix sums, dp, counts, ...).

    pointers   {"i": "i", "mid": "(lo + hi) // 2"}  label -> index expression
    mark       [("range(0, lo)", "discard"), ("[j]", "compare")]  expression -> role
    windows    [window(...)]  brackets under the cells
    cell_label template shown under each index, with `idx` available
    """
    return dict(type="array", data=data, title=title or data, pointers=pointers or {},
                mark=mark or [], windows=windows or [], cell_label=cell_label,
                label_from=label_from)


def window(name, left, right, role="current", metric=None):
    """A bracket from index `left` to `right`; metric = (label, expr)."""
    return dict(name=name, left=left, right=right, role=role, metric=metric)


def cards(items):
    """Variable cards. item = (label, expr, color) ; expr starting with 't:' is a template."""
    return dict(type="cards", title="variables", items=items)


def mapview(data, title=None, lookup=None, current=None, kind="map"):
    """Hash map (kind='map') or set (kind='set') with inserted/updated/removed/hit/miss tags."""
    return dict(type="map", data=data, title=title or data, lookup=lookup,
                current=current, kind=kind)


def setview(data, title=None, lookup=None, current=None):
    return mapview(data, title, lookup, current, kind="set")


def seq(data, kind="stack", fmt="{x}", title=None):
    """Stack (kind='stack') or deque (kind='deque'); fmt is a template using `x`."""
    return dict(type="seq", data=data, kind=kind, fmt=fmt, title=title or data)


def bits(rows, width=8, title="binary"):
    """Binary rows: rows = [(label, expr)] for non-negative integers."""
    return dict(type="bits", rows=rows, width=width, title=title)


def intervals(data, title=None, pointer=None, mark=None):
    """Interval bars for a list of [start, end]; pointer = x-position expression."""
    return dict(type="intervals", data=data, title=title or data, pointer=pointer,
                mark=mark or [])


def heaptree(data, title=None, pointers=None, mark=None, ranges=False):
    """Binary tree drawn from a heap-ordered list (index 1 is the root)."""
    return dict(type="heaptree", data=data, title=title or data, pointers=pointers or {},
                mark=mark or [], ranges=ranges)


def table(data, title=None, mark=None, row_label="k="):
    """2D table for a list of lists; mark expressions give (row, col) pairs."""
    return dict(type="table", data=data, title=title or data, mark=mark or [], row_label=row_label)


def chips(data, title=None, mark=None):
    """A list of small lists (for example all subsets found so far)."""
    return dict(type="chips", data=data, title=title or data, mark=mark or [])


def console(title="output (print)"):
    """Text printed by the code so far."""
    return dict(type="console", title=title)
