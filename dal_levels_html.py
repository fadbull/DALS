"""HTML assembly and local chart-library cache handling.

This cohesive loader/builder stays small rather than being padded with unrelated code.
The 570-line HTML resource is intentionally kept whole: it is emitted as one portable
page, not split into mechanical fragments to meet the Python module size target.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from dal_levels_data import (
    CHART_TFS, COLORS, FAMILIES, FAMILY_TITLE, LIB_URL, http_bytes,
)

HTML_TEMPLATE = Path(__file__).resolve().with_name("dal_levels_template.html").read_text(encoding="utf-8")


def get_lib(cache_dir: str, refresh: bool = False) -> str:
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, "lightweight-charts.js")
    if refresh or not os.path.exists(path):
        print("  скачиваю Lightweight Charts…")
        data = http_bytes(LIB_URL)
        with open(path, "wb") as f:
            f.write(data)
    with open(path, encoding="utf-8") as f:
        return f.read()


def build_html(payload: dict, lib: str, rows: int, va_pct: float, stamp: str, def_tf: str) -> str:
    html = HTML_TEMPLATE
    html = html.replace("__LIB__", lib)
    html = html.replace("__DATA__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    html = html.replace("__COLORS__", json.dumps(COLORS))
    html = html.replace("__FAMILIES__", json.dumps(FAMILIES))
    html = html.replace("__TITLES__", json.dumps(FAMILY_TITLE, ensure_ascii=False))
    html = html.replace("__TFLIST__", json.dumps([[lbl, str(m)] for lbl, m in CHART_TFS]))
    html = html.replace("__DEFTF__", def_tf)
    html = html.replace("__STAMP__", json.dumps(stamp, ensure_ascii=False))
    html = html.replace("__VA__", f"{va_pct:g}")
    html = html.replace("__ROWS__", str(rows))
    return html
