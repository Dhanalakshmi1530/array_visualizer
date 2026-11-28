"""Array Visualizer: 25 array techniques, plus your own pasted code, step by step.
Run:  streamlit run app.py"""
import json
import os
import random

import streamlit as st
import streamlit.components.v1 as components

from core.custom import ALLOWED_MODULES, analyze, build_custom_trace
from core.engine import build_trace
from core.player import render_html
from core.registry import BY_ID, SPECS
from core.spec import clean_inputs, parse_text, random_inputs
from core.techniques import TECHNIQUES

def _allow_run_code() -> bool:
    """Set ALLOW_RUN_CODE=0 (environment variable or Streamlit secret) on a public server so visitors
    cannot run text they typed. Default: allowed (your own computer, or Stlite where it runs in the visitor's browser)."""
    value = (os.environ.get("ALLOW_RUN_CODE") or "").strip().lower()
    if not value:
        try:
            value = str(st.secrets.get("ALLOW_RUN_CODE", "")).strip().lower()
        except Exception:                                  # no secrets file: fine
            value = ""
    return value not in ("0", "false", "no", "off")


ALLOW_RUN_CODE = _allow_run_code()

st.set_page_config(page_title="Array Visualizer", layout="wide")
st.markdown("<style>.block-container{padding-top:1.2rem}"
            "textarea{font-family:ui-monospace,Consolas,Menlo,monospace!important;font-size:13px!important}</style>",
            unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def trace_for(spec_id: str, inputs_json: str) -> dict:
    return build_trace(BY_ID[spec_id], json.loads(inputs_json))


def as_text(p, value):
    if p.kind == "array":
        return ", ".join(str(v) for v in value)
    if p.kind == "rows":
        return "; ".join(", ".join(str(v) for v in row) for row in value)
    return str(value)


def show_player(html: str, filename: str, sidebar_download=True):
    if hasattr(st, "iframe"):                      # newer Streamlit: components.html is being removed
        st.iframe(html, height=1060)
    else:
        components.html(html, height=1060, scrolling=True)
    target = st.sidebar if sidebar_download else st
    target.download_button("Download standalone HTML", html, file_name=filename, mime="text/html",
                           use_container_width=True)


# ---------------------------------------------------------------- built-in techniques

def builtin_page():
    sb = st.sidebar
    tech = sb.selectbox("Technique", list(TECHNIQUES), key="tech",
                        format_func=lambda n: f"{n}. {TECHNIQUES[n]['name']}")
    options = [s.id for s in SPECS if s.technique == tech]
    spec_id = options[0] if len(options) == 1 else sb.selectbox("Algorithm", options, key=f"algo:{tech}",
                                                                 format_func=lambda i: BY_ID[i].title)
    spec = BY_ID[spec_id]
    sb.caption(TECHNIQUES[tech]["signal"])

    source = sb.radio("Input", ["Preset", "Custom", "Random"], horizontal=True, key=f"src:{spec.id}")
    if source == "Preset":
        name = sb.selectbox("Preset", list(spec.presets), key=f"preset:{spec.id}")
        raw = spec.presets[name]
    elif source == "Custom":
        base = next(iter(spec.presets.values()))
        raw = {}
        try:
            for p in spec.params:
                text = sb.text_input(p.label or p.name, as_text(p, base[p.name]), key=f"in:{spec.id}:{p.name}", help=p.hint)
                raw[p.name] = parse_text(p, text)
        except ValueError as e:
            st.error(str(e))
            st.stop()
    else:
        seed_key = f"seed:{spec.id}"
        st.session_state.setdefault(seed_key, 1)
        if sb.button("New random input", use_container_width=True):
            st.session_state[seed_key] += 1
        raw = random_inputs(spec, random.Random(st.session_state[seed_key]))

    inputs, error = clean_inputs(spec, raw)
    if error:
        st.error(error)
        st.stop()
    if source != "Custom":
        for p in spec.params:
            sb.caption(f"**{p.label or p.name}**: {as_text(p, inputs[p.name])}")

    trace = trace_for(spec.id, json.dumps(inputs, sort_keys=True))
    if trace["warnings"]:
        st.warning("Narration warnings: " + "; ".join(trace["warnings"][:3]))
    show_player(render_html(trace), f"{spec.id}.html")


# ---------------------------------------------------------------- paste your own code

EXAMPLES = {
    "Maximum subarray (Kadane)": dict(
        problem="Given an integer array nums, find the contiguous subarray with the largest sum and return that sum.",
        code="def max_subarray(nums):\n    best = cur = nums[0]\n    for i in range(1, len(nums)):\n        cur = max(nums[i], cur + nums[i])\n        best = max(best, cur)\n    return best\n",
        args=dict(nums="[-2, 1, -3, 4, -1, 2, 1, -5, 4]")),
    "Two Sum (LeetCode class style)": dict(
        problem="Return the indices of the two numbers that add up to target.",
        code="class Solution:\n    def twoSum(self, nums: List[int], target: int) -> List[int]:\n        seen = {}\n        for i, x in enumerate(nums):\n            if target - x in seen:\n                return [seen[target - x], i]\n            seen[x] = i\n        return []\n",
        args=dict(nums="[2, 11, 5, 7, 15]", target="9")),
    "Longest substring with at most k distinct characters": dict(
        problem="Find the length of the longest substring of s that has at most k different characters.",
        code="def longest(s, k):\n    count = {}\n    left = 0\n    best = 0\n    for right in range(len(s)):\n        count[s[right]] = count.get(s[right], 0) + 1\n        while len(count) > k:\n            count[s[left]] -= 1\n            if count[s[left]] == 0:\n                del count[s[left]]\n            left += 1\n        best = max(best, right - left + 1)\n    return best\n",
        args=dict(s="'eceba'", k="2")),
    "Loose script (no function)": dict(
        problem="Print the odd numbers in the list.",
        code="a = [1, 2, 3, 4, 5, 6]\n\nfor i in a:\n    if i % 2 != 0:\n        print(i)\n",
        args=dict()),
    "Loose script with a hash map": dict(
        problem="Find two numbers that add up to the target.",
        code="nums = [2, 11, 5, 7, 15]\ntarget = 9\nseen = {}\nfor i in range(len(nums)):\n    need = target - nums[i]\n    if need in seen:\n        print(seen[need], i)\n        break\n    seen[nums[i]] = i\n",
        args=dict()),
    "Binary search": dict(
        problem="Return the index of target in the sorted list nums, or -1.",
        code="def search(nums, target):\n    lo, hi = 0, len(nums) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if nums[mid] == target:\n            return mid\n        if nums[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n",
        args=dict(nums="[1, 3, 5, 7, 9, 11, 13]", target="9")),
}


def _load_example():
    ex = EXAMPLES.get(st.session_state.get("example"))
    if not ex:
        return
    st.session_state["problem"] = ex["problem"]
    st.session_state["code"] = ex["code"]
    entries = analyze(ex["code"])
    st.session_state["entry"] = entries[0]["label"]
    for p, text in ex["args"].items():
        st.session_state[f"arg:{entries[0]['label']}:{p}"] = text
    st.session_state["viz_on"] = True


def paste_page():
    first = next(iter(EXAMPLES.values()))
    if "code" not in st.session_state:                     # first visit: a working example, ready to run
        st.session_state["code"] = first["code"]
        st.session_state["problem"] = first["problem"]
        for pname, text in first["args"].items():
            st.session_state[f"arg:{analyze(first['code'])[0]['label']}:{pname}"] = text
        st.session_state["viz_on"] = True
    st.sidebar.selectbox("Load an example", [""] + list(EXAMPLES), key="example", on_change=_load_example,
                         format_func=lambda x: x or "Choose…")
    st.sidebar.caption("Paste any Python function. It runs on this computer, so only paste code you trust. "
                       f"Imports allowed: {', '.join(sorted(ALLOWED_MODULES))}.")

    left, right = st.columns([1, 1])
    left.text_area("Problem or question (optional)", key="problem", height=110,
                   help="Shown in the How it works panel next to the visualization.")
    code = right.text_area("Python code (press Ctrl+Enter to apply)", key="code", height=300)
    try:
        entries = analyze(code)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    labels = [e["label"] for e in entries]
    if st.session_state.get("entry") not in labels:
        st.session_state["entry"] = labels[0]
    label = left.selectbox("What to run", labels, key="entry") if len(labels) > 1 else labels[0]
    entry = next(e for e in entries if e["label"] == label)

    texts = {}
    if entry["kind"] == "script":
        st.caption("This runs your whole script from the first line, so no inputs are needed. "
                   "Put the values in the code itself. print() output appears in the output box.")
    else:
        st.markdown("**Inputs** (write Python values such as `[1, 2, 3]`, `5`, `'abc'` or `{'a': 1}`)")
        cols = st.columns(max(len(entry["params"]), 1))
        for col, (name, default) in zip(cols, entry["params"]):
            texts[name] = col.text_input(name + (f"  (default {default})" if default else ""),
                                         key=f"arg:{label}:{name}", placeholder="[1, 2, 3]")
    if st.button("Visualize", type="primary"):
        st.session_state["viz_on"] = True
    if not st.session_state.get("viz_on"):
        st.info("Fill in the inputs, then press **Visualize**. Pick an example in the sidebar to start quickly.")
        st.stop()
    try:
        trace = build_custom_trace(code, label, texts, st.session_state.get("problem", ""))
    except ValueError as e:
        st.error(str(e))
        st.stop()
    for note in trace["notes"]:
        st.info(note)
    if trace["error"]:
        st.warning(f"Your code stopped with an error: {trace['error']}. The steps before the error are shown below.")
    show_player(render_html(trace), "my_code.html", sidebar_download=False)


# ---------------------------------------------------------------- page switch

st.sidebar.header("Array Visualizer")
if ALLOW_RUN_CODE:
    mode = st.sidebar.radio("Mode", ["25 techniques", "Paste your code"], key="mode")
else:
    mode = "25 techniques"
    st.sidebar.caption("Pasting code is turned off on this site. Run the app on your own computer to use it.")
if mode == "25 techniques":
    builtin_page()
else:
    paste_page()
