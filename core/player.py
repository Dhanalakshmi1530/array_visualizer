"""Turns a trace into one self-contained HTML page (no network, no external files)."""
import json
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "player" / "player.html"


def render_html(trace: dict) -> str:
    data = json.dumps(trace, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    return TEMPLATE.read_text(encoding="utf-8").replace("/*TRACE_JSON*/null", data)
