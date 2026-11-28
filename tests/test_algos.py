"""Correctness, determinism, narration and view coverage for every algorithm."""
import copy
import json
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.engine import MAX_STEPS, build_trace, source_info
from core.registry import SPECS
from core.safe_eval import evaluate, render
from core.spec import clean_inputs, random_inputs
from core.techniques import TECHNIQUES

IDS = [s.id for s in SPECS]


def _same(spec, ret, inputs):
    ref = spec.reference(**copy.deepcopy(inputs))
    if spec.compare:
        return spec.compare(ret, ref, inputs)
    return ret == ref


def test_all_25_techniques_have_an_algorithm():
    assert set(TECHNIQUES) == set(range(1, 26))
    assert {s.technique for s in SPECS} == set(range(1, 26))


@pytest.mark.parametrize("spec", SPECS, ids=IDS)
def test_presets_are_correct_and_clean(spec):
    assert len(spec.presets) >= 2
    for name, raw in spec.presets.items():
        inputs, err = clean_inputs(spec, raw)
        assert err is None, f"{spec.id}/{name}: {err}"
        t = build_trace(spec, raw)
        assert t["error"] is None, t["error"]
        assert not t["truncated"], f"{spec.id}/{name} truncated"
        assert t["warnings"] == [], t["warnings"]
        assert 1 <= len(t["steps"]) <= MAX_STEPS
        assert _same(spec, t["return_value"], inputs), f"{spec.id}/{name}: {t['return_value']}"


@pytest.mark.parametrize("spec", SPECS, ids=IDS)
def test_random_inputs_match_reference(spec):
    for seed in range(60):
        inputs = random_inputs(spec, random.Random(seed))
        t = build_trace(spec, inputs)
        assert t["error"] is None and not t["truncated"] and t["warnings"] == [], (seed, inputs, t["error"], t["warnings"][:2])
        assert _same(spec, t["return_value"], inputs), f"{spec.id} seed {seed} {inputs} -> {t['return_value']}"


@pytest.mark.parametrize("spec", SPECS, ids=IDS)
def test_trace_is_deterministic_and_json(spec):
    raw = next(iter(spec.presets.values()))
    a = json.dumps(build_trace(spec, raw), sort_keys=True)
    b = json.dumps(build_trace(spec, raw), sort_keys=True)
    assert a == b


@pytest.mark.parametrize("spec", SPECS, ids=IDS)
def test_every_statement_has_narration_and_none_is_stale(spec):
    info = source_info(spec.func)
    stmt_texts = set(info["stmts"].values())
    assert stmt_texts == set(spec.narrate), (
        f"missing: {stmt_texts - set(spec.narrate)} stale: {set(spec.narrate) - stmt_texts}")


@pytest.mark.parametrize("spec", SPECS, ids=IDS)
def test_highlighted_line_is_an_executed_statement(spec):
    info = source_info(spec.func)
    t = build_trace(spec, next(iter(spec.presets.values())))
    for s in t["steps"]:
        assert s["line"] in info["stmts"], (s["line"], info["body"][s["line"] - 1])
        assert t["code"][s["line"] - 1].strip() == info["stmts"][s["line"]]


@pytest.mark.parametrize("spec", SPECS, ids=IDS)
def test_every_container_variable_is_drawn_or_hidden(spec):
    """No list/dict/set/deque variable may be left out of the picture silently."""
    t = build_trace(spec, next(iter(spec.presets.values())))
    drawn = {v["data"] for v in spec.views if "data" in v}
    # collect container variables from the raw run
    from core.engine import _run
    info = source_info(spec.func)
    inputs, _ = clean_inputs(spec, next(iter(spec.presets.values())))
    steps = _run(info["codes"], info["offset"], spec.func,
                 [copy.deepcopy(inputs[p.name]) for p in spec.params], MAX_STEPS)[0].steps
    containers = {k for s in steps for k, v in s["vars"].items() if isinstance(v, (list, dict, set, tuple)) or type(v).__name__ == "deque"}
    missing = containers - drawn - set(spec.hidden)
    # input parameters that are plain configuration (e.g. update lists drawn as chips) must still be drawn
    assert not missing, f"{spec.id}: not drawn: {missing}"


@pytest.mark.parametrize("spec", SPECS, ids=IDS)
def test_view_expressions_resolve_somewhere(spec):
    """Every pointer / window / card expression must produce a value in at least one step."""
    t = build_trace(spec, next(iter(spec.presets.values())))
    for k, v in enumerate(spec.views):
        seen = False
        for s in t["steps"]:
            r = s["v"][k]
            if v["type"] == "array" and (r["pointers"] or r["marks"] or r["windows"] or r["cells"]):
                seen = True
            elif v["type"] == "cards" and any(i["value"] != "–" for i in r["items"]):
                seen = True
            elif v["type"] in ("map", "seq", "chips", "intervals", "table", "heaptree", "bits"):
                seen = True
        assert seen, f"{spec.id}: view {k} ({v['type']}) never shows anything"


def test_invalid_inputs_give_plain_errors():
    spec = next(s for s in SPECS if s.id == "two_sum_hash")
    _, err = clean_inputs(spec, dict(nums=[], target=9))
    assert err and "numbers" in err
    _, err = clean_inputs(spec, dict(nums=[1, 2], target=999))
    assert err and "target" in err


def test_step_limit_is_reported_not_hidden():
    spec = next(s for s in SPECS if s.id == "merge_sort")
    t = build_trace(spec, dict(nums=[8, 7, 6, 5, 4, 3, 2, 1]), max_steps=20)
    assert t["truncated"] and len(t["steps"]) == 20 and t["result"] is None


def test_safe_eval_blocks_unsafe_code():
    for bad in ["__import__('os')", "open('x')", "().__class__", "x.y", "[i for i in range(3)]", "lambda: 1"]:
        with pytest.raises(Exception):
            evaluate(bad, {"x": 1})
    assert evaluate("a[1] + len(a) * 2", {"a": [1, 2, 3]}) == 8
    assert render("{a[0]} and {nz(b, 5)}", {"a": [4], "b": None}) == "4 and 5"
    with pytest.raises(NameError):
        evaluate("typo", {}, frozenset({"other"}))
    assert evaluate("later", {}, frozenset({"later"})) is None


def test_kadane_matches_the_reference_example():
    spec = next(s for s in SPECS if s.id == "kadane")
    t = build_trace(spec, dict(nums=[-2, 1, -3, 4, -1, 2, 1, -5, 4]))
    first = t["steps"][0]
    assert first["line"] == 1
    assert first["message"] == "Initialize max_so_far and current_sum to nums[0] (-2)."
    assert t["return_value"] == [6, 3, 6]
    assert t["code"][0] == "max_so_far = current_sum = nums[0]"
    assert t["code"][1] == "start = end = max_start = max_end = 0"
    assert len(t["code"]) == 14   # 12 reference lines + `end = i` + the return line
    win = [w for w in t["steps"][-1]["v"][0]["windows"] if w["name"] == "best window"][0]
    assert (win["left"], win["right"]) == (3, 6)


def test_window_events_follow_real_pointer_moves():
    spec = next(s for s in SPECS if s.id == "min_subarray_len")
    t = build_trace(spec, dict(nums=[2, 3, 1, 2, 4, 3], target=7))
    events = [w["event"] for s in t["steps"] for w in s["v"][0]["windows"] if w["event"]]
    assert "expand" in events and "shrink" in events


def test_map_tags_follow_real_operations():
    spec = next(s for s in SPECS if s.id == "longest_k_distinct")
    t = build_trace(spec, dict(nums=[1, 2, 1, 2, 3], k=2))
    tags = {e["tag"] for s in t["steps"] for e in s["v"][1]["entries"]}
    assert {"inserted", "updated", "removed"} <= tags


def test_recursion_depth_is_tracked():
    spec = next(s for s in SPECS if s.id == "merge_sort")
    t = build_trace(spec, dict(nums=[5, 2, 9, 1]))
    assert max(s["depth"] for s in t["steps"]) == 2


def test_every_algorithm_has_a_full_overview():
    from core.explanations import EXPLAIN
    assert set(EXPLAIN) == set(IDS)
    for sid, e in EXPLAIN.items():
        assert len(e["problem"]) > 10 and len(e["idea"]) > 30 and len(e["why"]) > 30, sid
        assert 2 <= len(e["steps"]) <= 5, sid


@pytest.mark.parametrize("spec", SPECS, ids=IDS)
def test_every_step_has_value_details_somewhere(spec):
    t = build_trace(spec, next(iter(spec.presets.values())))
    assert any(s["detail"] for s in t["steps"]), spec.id
    assert all(isinstance(s["detail"], list) for s in t["steps"])


def test_details_show_real_numbers():
    spec = next(s for s in SPECS if s.id == "kadane")
    t = build_trace(spec, dict(nums=[-2, 1, -3, 4, -1, 2, 1, -5, 4]))
    by_line = {}
    for s in t["steps"]:
        by_line.setdefault(s["line"], []).append(s)
    cond = by_line[4][0]["detail"]          # if nums[i] > current_sum + nums[i]:  with i = 1
    assert any("1 > -2 + 1" in d for d in cond), cond
    assert any("True" in d for d in cond)
    aug = by_line[8][0]["detail"]           # current_sum += nums[i]
    assert any("current_sum" in d for d in aug), aug
