"""Auto-discovers every algorithm spec in the algos package."""
import importlib
import pkgutil

import algos


def load_specs():
    specs = []
    for m in pkgutil.iter_modules(algos.__path__):
        specs.extend(importlib.import_module(f"algos.{m.name}").SPECS)
    specs.sort(key=lambda s: (s.technique, s.title))
    ids = [s.id for s in specs]
    assert len(ids) == len(set(ids)), "duplicate algorithm ids"
    return specs


SPECS = load_specs()
BY_ID = {s.id: s for s in SPECS}
