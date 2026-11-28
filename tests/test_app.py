"""The Streamlit page runs for every technique and algorithm without exceptions."""
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _app():
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)


def test_app_starts():
    at = _app().run()
    assert not at.exception, at.exception


def test_every_technique_renders():
    at = _app().run()
    for n in range(1, 26):
        at.sidebar.selectbox(key="tech").set_value(n).run()
        assert not at.exception, (n, at.exception)
        assert not at.error, (n, [e.value for e in at.error])


def test_custom_input_validation_shows_plain_error():
    at = _app().run()
    at.sidebar.selectbox(key="tech").set_value(7).run()          # Kadane
    at.sidebar.radio(key="src:kadane").set_value("Custom").run()
    at.sidebar.text_input[0].set_value("1, 2, 500").run()
    assert at.error and "between" in at.error[0].value


def test_random_input_works():
    at = _app().run()
    at.sidebar.radio(key="src:longest_consecutive").set_value("Random").run()
    assert not at.exception and not at.error


def test_paste_page_runs_examples_and_reports_mistakes():
    at = _app().run()
    at.sidebar.radio(key="mode").set_value("Paste your code").run()
    assert not at.exception, at.exception
    assert not at.error                                      # first visit already runs the default example
    for name in ["Maximum subarray (Kadane)", "Two Sum (LeetCode class style)",
                 "Longest substring with at most k distinct characters", "Binary search",
                 "Loose script (no function)", "Loose script with a hash map"]:
        at.sidebar.selectbox(key="example").set_value(name).run()
        assert not at.exception and not at.error, (name, [e.value for e in at.error])
    at.text_area(key="code").set_value("def f(:\n  pass").run()
    assert at.error and "Syntax error" in at.error[0].value
    at.text_area(key="code").set_value("def f(x):\n    return x\n").run()
    at.text_input(key="arg:f:x").set_value("[1, 2").run()
    assert at.error and "Python value" in at.error[0].value
