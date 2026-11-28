"""AlgoSpec: one small declaration per algorithm (code + narration + views)."""
import copy
import random
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class Param:
    name: str
    kind: str                      # "array" | "int" | "rows"
    default: Any
    lo: int = -99
    hi: int = 99
    min_len: int = 1
    max_len: int = 12
    sort: bool = False             # sort array input (for sorted-array algorithms)
    width: int = 2                 # numbers per row for kind="rows"
    label: str = ""
    rlo: Optional[int] = None      # random value range (defaults to -9..9 clipped to lo..hi)
    rhi: Optional[int] = None

    @property
    def hint(self):
        if self.kind == "array":
            return f"numbers separated by commas ({self.min_len}-{self.max_len} values, {self.lo} to {self.hi})"
        if self.kind == "rows":
            return f"rows separated by ';', {self.width} numbers each, e.g. " + \
                   "; ".join(", ".join(str(v) for v in r) for r in self.default[:2])
        return f"a whole number from {self.lo} to {self.hi}"


class P:
    @staticmethod
    def array(name, default, **kw):
        return Param(name, "array", default, **kw)

    @staticmethod
    def int(name, default, lo=0, hi=99, **kw):
        return Param(name, "int", default, lo=lo, hi=hi, **kw)

    @staticmethod
    def rows(name, default, width=2, max_len=6, **kw):
        return Param(name, "rows", default, width=width, max_len=max_len, **kw)


@dataclass
class Spec:
    id: str
    technique: int
    title: str
    subtitle: str
    time: str
    space: str
    params: list
    presets: dict                  # preset name -> {param: value}
    func: Callable
    reference: Callable            # trusted answer for tests: reference(**inputs)
    views: list
    narrate: dict                  # stripped source line -> template | {"if","then","else"}
    result: Callable = None        # (returned_value, inputs) -> text
    check: Callable = None         # (inputs) -> error text or None
    rand: Callable = None          # (random.Random) -> inputs
    hidden: tuple = ()             # variables intentionally not drawn
    compare: Callable = None       # (returned, reference_value, inputs) -> bool; default: ==
    note: str = ""                 # one-line hint shown under the title


# ---------- parsing and validation ----------

_INT = re.compile(r"-?\d+")


def parse_text(p: Param, text: str):
    nums = lambda s: [int(x) for x in _INT.findall(s)]
    if p.kind == "array":
        return nums(text)
    if p.kind == "int":
        v = nums(text)
        if len(v) != 1:
            raise ValueError(f"{p.name}: enter one whole number")
        return v[0]
    rows = [nums(r) for r in text.split(";") if r.strip()]
    return rows


def validate_param(p: Param, v):
    name = p.label or p.name
    if p.kind == "int":
        if not isinstance(v, int) or not p.lo <= v <= p.hi:
            return f"{name}: enter a whole number from {p.lo} to {p.hi}."
    elif p.kind == "array":
        if not isinstance(v, list) or not p.min_len <= len(v) <= p.max_len:
            return f"{name}: enter {p.min_len} to {p.max_len} numbers."
        if any(x < p.lo or x > p.hi for x in v):
            return f"{name}: every number must be between {p.lo} and {p.hi}."
    else:
        if not v or len(v) > p.max_len:
            return f"{name}: enter 1 to {p.max_len} rows separated by ';'."
        if any(len(r) != p.width for r in v):
            return f"{name}: each row needs exactly {p.width} numbers."
        if any(x < p.lo or x > p.hi for r in v for x in r):
            return f"{name}: every number must be between {p.lo} and {p.hi}."
    return None


def clean_inputs(spec: Spec, raw: dict):
    """Return (inputs, error). Never raises for bad user input."""
    out = {}
    for p in spec.params:
        v = copy.deepcopy(raw.get(p.name, p.default))
        err = validate_param(p, v)
        if err:
            return None, err
        if p.kind == "array" and p.sort:
            v = sorted(v)
        out[p.name] = v
    if spec.check:
        err = spec.check(out)
        if err:
            return None, err
    return out, None


def random_inputs(spec: Spec, rng: random.Random):
    """Seeded random inputs that pass validation (falls back to the first preset)."""
    for _ in range(60):
        if spec.rand:
            raw = spec.rand(rng)
        else:
            raw = {}
            for p in spec.params:
                lo = p.rlo if p.rlo is not None else max(p.lo, -9)
                hi = p.rhi if p.rhi is not None else min(p.hi, 9)
                if p.kind == "array":
                    n = rng.randint(min(max(p.min_len, 5), p.max_len), min(p.max_len, 9))
                    raw[p.name] = [rng.randint(lo, hi) for _ in range(n)]
                elif p.kind == "int":
                    raw[p.name] = rng.randint(max(p.lo, lo), min(p.hi, hi))
                else:
                    raw[p.name] = [[rng.randint(lo, hi) for _ in range(p.width)]
                                   for _ in range(rng.randint(2, min(p.max_len, 5)))]
        inputs, err = clean_inputs(spec, raw)
        if not err:
            return inputs
    return clean_inputs(spec, next(iter(spec.presets.values())))[0]
