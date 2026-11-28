"""ALLOW_RUN_CODE=0 turns off the 'Paste your code' page (for hosts like Streamlit Cloud)."""
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import core.custom as custom


def _app():
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=90)


def test_by_default_the_paste_page_is_available():
    at = _app().run()
    assert "Paste your code" in at.sidebar.radio(key="mode").options


def test_with_the_guard_on_there_is_no_mode_switch_and_no_text_boxes(monkeypatch):
    monkeypatch.setenv("ALLOW_RUN_CODE", "0")
    at = _app().run()
    assert not at.exception, at.exception
    assert "mode" not in [r.key for r in at.sidebar.radio]
    assert len(at.text_area) == 0


def test_with_the_guard_on_typed_code_never_runs_even_if_the_page_state_is_forged(monkeypatch):
    monkeypatch.setenv("ALLOW_RUN_CODE", "0")
    calls = []
    monkeypatch.setattr(custom, "build_custom_trace", lambda *a, **k: calls.append(a) or {})
    at = _app().run()
    at.session_state["mode"] = "Paste your code"
    at.session_state["code"] = "print('forged')"
    at.run()
    assert not at.exception, at.exception
    assert calls == []
    assert at.sidebar.selectbox(key="tech").value == 1


def test_every_technique_still_works_with_the_guard_on(monkeypatch):
    monkeypatch.setenv("ALLOW_RUN_CODE", "0")
    at = _app().run()
    for n in range(1, 26):
        at.sidebar.selectbox(key="tech").set_value(n).run()
        assert not at.exception and not at.error, n


def test_guard_values_are_understood(monkeypatch):
    for value, allowed in [("0", False), ("false", False), ("off", False), ("1", True), ("", True)]:
        monkeypatch.setenv("ALLOW_RUN_CODE", value)
        at = _app().run()
        assert ("mode" in [r.key for r in at.sidebar.radio]) == allowed, value
