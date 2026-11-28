"""Pasted code: parsing, safety limits, auto-detected views and generated explanations."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.custom import analyze, build_custom_trace
from core.player import render_html

KADANE = """def max_sub(nums):
    best = cur = nums[0]
    for i in range(1, len(nums)):
        cur = max(nums[i], cur + nums[i])
        best = max(best, cur)
    return best
"""
TWO_SUM = """class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        seen = {}
        for i, x in enumerate(nums):
            if target - x in seen:
                return [seen[target - x], i]
            seen[x] = i
        return []
"""
WINDOW = """def longest(s, k):
    count = {}
    left = 0
    best = 0
    for right in range(len(s)):
        count[s[right]] = count.get(s[right], 0) + 1
        while len(count) > k:
            count[s[left]] -= 1
            if count[s[left]] == 0:
                del count[s[left]]
            left += 1
        best = max(best, right - left + 1)
    return best
"""


def test_kadane_style_code_is_traced_and_explained():
    t = build_custom_trace(KADANE, "max_sub", {"nums": "[-2, 1, -3, 4, -1, 2, 1, -5, 4]"})
    assert t["error"] is None and t["result"] == "Returned 6"
    assert [v["type"] for v in t["views"]] == ["array", "cards"]
    assert any("1 > " in d or "max(" in d for s in t["steps"] for d in s["detail"])
    assert all(s["message"] for s in t["steps"])
    assert t["code"][0].startswith("def max_sub")


def test_leetcode_class_style_works_without_imports():
    entries = analyze(TWO_SUM)
    assert [e["label"] for e in entries] == ["Solution.twoSum"]
    assert [p for p, _ in entries[0]["params"]] == ["nums", "target"]
    t = build_custom_trace(TWO_SUM, "Solution.twoSum", {"nums": "[2, 7, 11, 15]", "target": "9"})
    assert t["result"] == "Returned [0, 1]"
    assert [v["type"] for v in t["views"]] == ["array", "map", "cards"]
    tags = {e["tag"] for s in t["steps"] for e in s["v"][1]["entries"]}
    assert "inserted" in tags


def test_string_argument_is_drawn_as_characters_with_a_window_and_map():
    t = build_custom_trace(WINDOW, "longest", {"s": "'eceba'", "k": "2"})
    assert t["result"] == "Returned 3"
    assert [v["type"] for v in t["views"]] == ["array", "map", "cards"]
    last = t["steps"][-1]["v"][0]
    assert last["cells"] == list("eceba")
    assert any(w["event"] for s in t["steps"] for w in s["v"][0]["windows"])


def test_recursion_shows_depth():
    t = build_custom_trace("def fib(n):\n    if n < 2:\n        return n\n    return fib(n - 1) + fib(n - 2)\n", "fib", {"n": "4"})
    assert t["result"] == "Returned 3"
    assert max(s["depth"] for s in t["steps"]) == 3


def test_branch_result_comes_from_real_control_flow():
    t = build_custom_trace("def f(x):\n    if x.isdigit():\n        return 1\n    return 0\n", "f", {"x": "'12'"})
    msg = [s["message"] for s in t["steps"] if s["line"] == 2][0]
    assert "Yes" in msg                     # .isdigit() cannot be evaluated by the safe evaluator, flow decides


@pytest.mark.parametrize("code,fragment", [
    ("def f(:\n  pass", "Syntax error on line 1"),
    ("import os\ndef f(x):\n    return 1", "cannot be imported"),
    ("import math\nfrom typing import List", "nothing to run"),
    ("", "Paste some Python code"),
])
def test_user_mistakes_give_plain_errors(code, fragment):
    with pytest.raises(ValueError) as e:
        build_custom_trace(code, "f", {"x": "1"})
    assert fragment in str(e.value)


def test_missing_or_bad_arguments_are_explained():
    with pytest.raises(ValueError, match="Give a value for `nums`"):
        build_custom_trace(KADANE, "max_sub", {"nums": ""})
    with pytest.raises(ValueError, match="Python value"):
        build_custom_trace(KADANE, "max_sub", {"nums": "[1, 2,"})
    with pytest.raises(ValueError, match="too big"):
        build_custom_trace(KADANE, "max_sub", {"nums": str(list(range(200)))})


def test_infinite_loop_is_stopped_and_reported():
    t = build_custom_trace("def f(x):\n    while True:\n        x += 1\n", "f", {"x": "0"})
    assert t["truncated"] and t["result"] is None
    assert any("stopped" in n for n in t["notes"])


def test_runtime_error_is_reported_with_the_line():
    t = build_custom_trace("def f(x):\n    return [1][x]\n", "f", {"x": "5"})
    assert "IndexError" in t["error"] and "line 2" in t["error"]
    assert t["steps"]                         # everything before the error is still shown


def test_custom_trace_renders_in_the_player():
    t = build_custom_trace(KADANE, "max_sub", {"nums": "[3, -1, 2]"})
    html = render_html(t)
    assert "max_sub" in html and "<script>" in html


USER_SCRIPT = "a = [1, 2, 3, 4, 5, 6]\n\nfor i in a:\n    if i % 2 != 0:\n        print(i)\n"


def test_loose_script_runs_prints_and_walks_the_array():
    entries = analyze(USER_SCRIPT)
    assert entries[0]["label"].startswith("Whole script")
    t = build_custom_trace(USER_SCRIPT, entries[0]["label"], {})
    assert t["error"] is None and t["result"] == "Script finished"
    assert t["output"] == ["1", "3", "5"]
    assert [v["type"] for v in t["views"]] == ["array", "console", "cards"]
    assert t["code"][0] == "a = [1, 2, 3, 4, 5, 6]"              # the user's own lines and numbers
    # the loop variable i is drawn as a pointer on the array, moving one element at a time
    ptrs = [p["idx"] for s in t["steps"] for p in s["v"][0]["pointers"] if p["label"] == "i"]
    assert ptrs[:3] == [0, 0, 0] and max(ptrs) == 5
    assert t["steps"][-1]["v"][1]["lines"] == ["1", "3", "5"]
    assert any("prints: 3" in d for s in t["steps"] for d in s["detail"])


def test_script_with_hash_map_set_and_stack():
    code = ("nums = [2, 7, 11, 15]\ntarget = 9\nseen = {}\nfor i in range(len(nums)):\n"
            "    need = target - nums[i]\n    if need in seen:\n        print(seen[need], i)\n        break\n"
            "    seen[nums[i]] = i\n")
    t = build_custom_trace(code, "Whole script (run everything)", {})
    assert t["output"] == ["0 1"] and [v["type"] for v in t["views"]] == ["array", "map", "console", "cards"]
    assert {e["tag"] for s in t["steps"] for e in s["v"][1]["entries"]} >= {"inserted"}
    code2 = ("s = '(())'\nstack = []\nseen = set()\nfor ch in s:\n    if ch == '(':\n        stack.append(ch)\n"
             "    else:\n        stack.pop()\n    seen.add(len(stack))\nprint(len(stack) == 0)\n")
    t = build_custom_trace(code2, "Whole script (run everything)", {})
    assert t["output"] == ["True"]
    assert [v["type"] for v in t["views"]] == ["array", "seq", "map", "console", "cards"] or \
        {"array", "seq", "map", "console"} <= {v["type"] for v in t["views"]}
    assert t["steps"][0]["v"][0]["cells"] == list("(())")


def test_script_steps_into_functions_it_defines():
    code = "def square(n):\n    return n * n\n\ntotal = 0\nfor k in range(3):\n    total += square(k)\nprint(total)\n"
    t = build_custom_trace(code, "Whole script (run everything)", {})
    assert t["output"] == ["5"] and max(s["depth"] for s in t["steps"]) == 1
    call = [s for s in t["steps"] if s["message"].startswith("Call `square(2)`")]
    assert call and any("n = 2" in d for d in call[0]["detail"])
    back = [s for s in t["steps"] if s["message"].startswith("Back from `square`, it returned 4")]
    assert back and "`total` changes from 1 to 5" in back[0]["message"]


def test_input_is_refused_with_a_helpful_message():
    t = build_custom_trace("x = input()\n", "Whole script (run everything)", {})
    assert "input() is not available" in t["error"]
