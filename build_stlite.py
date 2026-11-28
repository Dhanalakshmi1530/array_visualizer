"""Bundle this Streamlit app into ONE static page that runs entirely in the browser (Stlite).

    python build_stlite.py          ->  docs/index.html

Upload docs/index.html to GitHub and turn on GitHub Pages (Settings > Pages > main branch, /docs folder).
Nothing runs on a server: Python runs inside the visitor's browser, so typed code cannot touch your machine.
"""
import json
from pathlib import Path

STLITE_VERSION = "1.12.2"            # pinned on purpose: change it only after testing the new version
ROOT = Path(__file__).resolve().parent
ENTRYPOINT = "app.py"
SKIP_DIRS = {"tests", "docs", "dist", "examples", ".venv", "venv", "__pycache__", ".pytest_cache", ".git",
             "node_modules"}
SKIP_FILES = {"build_stlite.py"}
KEEP_SUFFIXES = {".py", ".html"}     # the app's code and the player page

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#ffffff">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>__TITLE__</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@stlite/browser@__VERSION__/build/stlite.css">
</head>
<body>
<div id="root"></div>
<script type="module">
import { mount } from "https://cdn.jsdelivr.net/npm/@stlite/browser@__VERSION__/build/stlite.js";
const files = JSON.parse(document.getElementById("app-files").textContent);
mount({ entrypoint: "app.py", files }, document.getElementById("root"));
</script>
<script type="application/json" id="app-files">__FILES__</script>
</body>
</html>
"""


def collect_files(root=None):
    root = Path(root or ROOT)
    files = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if (not path.is_file() or path.suffix not in KEEP_SUFFIXES or path.name in SKIP_FILES
                or any(part in SKIP_DIRS for part in rel.parts[:-1])):
            continue
        files[rel.as_posix()] = path.read_text(encoding="utf-8")
    return files


def build(output=None, title=None):
    root = Path(ROOT)
    output = Path(output) if output else root / "docs" / "index.html"
    files = collect_files(root)
    if ENTRYPOINT not in files:
        raise SystemExit(f"{ENTRYPOINT} was not found in {root}")
    blob = json.dumps(files, ensure_ascii=False).replace("<", "\\u003c")      # cannot close the script tag
    page = (TEMPLATE.replace("__TITLE__", title or root.name.replace("_", " ").title())
            .replace("__VERSION__", STLITE_VERSION).replace("__FILES__", blob))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")
    return output


if __name__ == "__main__":
    out = build()
    print(f"Wrote {out} ({out.stat().st_size / 1024:.0f} KB, Stlite {STLITE_VERSION}).")
    print("Next: commit it, then GitHub > Settings > Pages > Branch: main, folder: /docs.")
