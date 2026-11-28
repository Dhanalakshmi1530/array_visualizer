"""build_stlite.py bundles the app into ONE static index.html that runs in the browser (GitHub Pages)."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build_stlite as b


def _files(html):
    blob = re.search(r'<script type="application/json" id="app-files">(.*?)</script>', html, re.S).group(1)
    return json.loads(blob)


@pytest.fixture(scope="module")
def html(tmp_path_factory):
    out = b.build(tmp_path_factory.mktemp("dist") / "index.html")
    return out.read_text(encoding="utf-8")


def test_the_bundle_contains_the_app_and_every_module_it_imports(html):
    files = _files(html)
    assert "app.py" in files and "core/engine.py" in files and "core/custom.py" in files
    assert "player/player.html" in files
    for path in (ROOT / "core").glob("*.py"):
        assert files[f"core/{path.name}"] == path.read_text(encoding="utf-8")


def test_the_bundle_leaves_out_tests_caches_and_the_build_script(html):
    files = _files(html)
    bad = [k for k in files if k.startswith(("tests/", ".venv", "docs/", ".git")) or "__pycache__" in k
           or k in ("build_stlite.py", "requirements.txt", "run.bat")]
    assert not bad, bad


def test_stlite_version_is_pinned_exactly_and_used_for_script_and_style(html):
    assert re.fullmatch(r"\d+\.\d+\.\d+", b.STLITE_VERSION)
    assert f"@stlite/browser@{b.STLITE_VERSION}/build/stlite.js" in html
    assert f"@stlite/browser@{b.STLITE_VERSION}/build/stlite.css" in html
    assert "@latest" not in html


def test_embedded_code_cannot_break_out_of_its_script_tag(html):
    blob = re.search(r'id="app-files">(.*?)</script>', html, re.S).group(1)
    assert "</script" not in blob.lower() and "<!--" not in blob


def test_the_page_is_phone_friendly_and_names_its_entrypoint(html):
    assert 'name="viewport"' in html and "width=device-width" in html
    assert 'entrypoint: "app.py"' in html


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_module_script_is_valid_javascript(html, tmp_path):
    code = re.search(r'<script type="module">(.*?)</script>', html, re.S).group(1)
    f = tmp_path / "boot.mjs"
    f.write_text(code, encoding="utf-8")
    r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_default_output_is_docs_index_html_which_github_pages_can_serve(tmp_path, monkeypatch):
    monkeypatch.setattr(b, "ROOT", tmp_path)
    (tmp_path / "app.py").write_text("print('hi')\n", encoding="utf-8")
    out = b.build()
    assert out == tmp_path / "docs" / "index.html" and out.exists()
    assert "docs/index.html" not in _files(out.read_text(encoding="utf-8"))      # never bundles its own output


def test_the_slower_browser_runtime_gets_a_longer_time_limit():
    from core import custom
    assert custom.time_limit_for("linux") == 4.0
    assert custom.time_limit_for("emscripten") > custom.time_limit_for("linux")
