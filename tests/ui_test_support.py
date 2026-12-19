#!/usr/bin/env python3
"""
Автотесты поведения дашборда (headless Chromium + Playwright).

Дашборд открывается со снимком данных (tests/snapshot_at.py), настройки
меняются ЧЕРЕЗ ИНТЕРФЕЙС (окно настроек, фишки, кнопки легенды), а проверяется
то, что реально нарисовано: app.js складывает каждый нарисованный элемент
в window.DRAWN.

    python3 tests/ui_test.py [snap.json]

Нужно: pip install playwright && python -m playwright install chromium
"""
import atexit
import json
import os
import re
import sys
import tempfile
import traceback
from contextlib import contextmanager

from playwright.sync_api import sync_playwright

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DASH = os.path.join(HERE, "dashboard")
FIB_KEY = {'1', '0.786', '0.705', '0.618', '0.5', '0', '-0.18', '-0.27', '-0.618'}


def build_page(snap_path):
    html = open(os.path.join(DASH, "index.html"), encoding="utf-8").read()
    lib = open(os.path.join(DASH, "lightweight-charts.js"), encoding="utf-8").read()
    app = open(os.path.join(DASH, "app.js"), encoding="utf-8").read()
    canvas = open(os.path.join(DASH, "app_indicator_canvas.js"), encoding="utf-8").read()
    indicators = open(os.path.join(DASH, "app_indicators.js"), encoding="utf-8").read()
    structure = open(os.path.join(DASH, "app_indicator_structure.js"), encoding="utf-8").read()
    settings = open(os.path.join(DASH, "app_settings.js"), encoding="utf-8").read()
    live = open(os.path.join(DASH, "app_live.js"), encoding="utf-8").read()
    bootstrap = open(os.path.join(DASH, "app_bootstrap.js"), encoding="utf-8").read()
    geometry = open(os.path.join(DASH, "draw_geometry.js"), encoding="utf-8").read()
    render = open(os.path.join(DASH, "draw_render.js"), encoding="utf-8").read()
    props = open(os.path.join(DASH, "draw_props.js"), encoding="utf-8").read()
    props_position = open(os.path.join(DASH, "draw_props_position.js"), encoding="utf-8").read()
    events = open(os.path.join(DASH, "draw_events.js"), encoding="utf-8").read()
    toolbar = open(os.path.join(DASH, "draw_toolbar.js"), encoding="utf-8").read()
    draw = open(os.path.join(DASH, "draw.js"), encoding="utf-8").read()
    mtf = open(os.path.join(DASH, "mtf_ema.js"), encoding="utf-8").read()
    rsi = open(os.path.join(DASH, "rsi.js"), encoding="utf-8").read()
    tpl = open(os.path.join(DASH, "draw_templates.js"), encoding="utf-8").read()
    snap = open(snap_path, encoding="utf-8").read()
    mock = ("<script>window.__SNAP=" + snap + ";"
            "window.fetch=async(p)=>({ok:true,json:async()=>p.startsWith('/api/snapshot')?window.__SNAP:"
            "{ts:Date.now()/1000,markupRev:window.__SNAP.markupRev,last:{}}});"
            "window.EventSource=class{constructor(u){this.url=u;window.__es=this}close(){}};"
            "try{if(!sessionStorage.getItem('keep')){localStorage.clear();sessionStorage.setItem('keep','1')}}catch(e){}"
            "</script>")
    html = html.replace('<script src="lightweight-charts.js"></script>', "<script>" + lib + "</script>" + mock)
    html = html.replace('<script src="mtf_ema.js"></script>', "<script>" + mtf + "</script>")
    html = html.replace('<script src="rsi.js"></script>', "<script>" + rsi + "</script>")
    html = html.replace('<script src="draw_templates.js"></script>', "<script>" + tpl + "</script>")
    html = html.replace('<script src="app.js"></script>', "<script>" + app + "</script>")
    html = html.replace('<script src="app_indicator_canvas.js"></script>', "<script>" + canvas + "</script>")
    html = html.replace('<script src="app_indicators.js"></script>', "<script>" + indicators + "</script>")
    html = html.replace('<script src="app_indicator_structure.js"></script>', "<script>" + structure + "</script>")
    html = html.replace('<script src="app_settings.js"></script>', "<script>" + settings + "</script>")
    html = html.replace('<script src="draw_geometry.js"></script>', "<script>" + geometry + "</script>")
    html = html.replace('<script src="draw_render.js"></script>', "<script>" + render + "</script>")
    html = html.replace('<script src="draw_props.js"></script>', "<script>" + props + "</script>")
    html = html.replace('<script src="draw_props_position.js"></script>', "<script>" + props_position + "</script>")
    html = html.replace('<script src="draw_events.js"></script>', "<script>" + events + "</script>")
    html = html.replace('<script src="draw_toolbar.js"></script>', "<script>" + toolbar + "</script>")
    html = html.replace('<script src="draw.js"></script>', "<script>" + draw + "</script>")
    html = html.replace('<script src="app_live.js"></script>', "<script>" + live + "</script>")
    html = html.replace('<script src="app_bootstrap.js"></script>', "<script>" + bootstrap + "</script>")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".html",
                                     dir=HERE, delete=False) as page:
        page.write(html)
        path = page.name
    atexit.register(lambda: os.path.exists(path) and os.unlink(path))
    return path


class UI:
    def __init__(self, pg):
        self.pg = pg

    def js(self, code):
        return self.pg.evaluate(code)

    def frame(self):
        self.pg.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        self.pg.wait_for_timeout(60)

    def drawn(self, ind=None):
        self.frame()
        d = self.js("window.DRAWN")
        return d.get(ind, []) if ind else d

    def reset(self, tf="15", sym=None):
        """Все индикаторы видимы, настройки по умолчанию, нужный ТФ."""
        self.js("""(() => {
            state.active = CATALOG.map(c => ({id: c.id, vis: true}));
            CATALOG.forEach(c => state.cfg[c.id] = clone(c.defaults));
            closeModals();
        })()""")
        if sym:
            self.js(f"state.sym = {json.dumps(sym)}")
        self.js(f"state.tf = '{tf}'; renderTop(); buildSeries(); changed();")
        self.frame()

    # ── настройки через окно ──
    def open_settings(self, ind):
        self.js(f"openSettings('{ind}')")
        self.pg.wait_for_selector("#setModal.open")

    def section(self, label):
        """Блок настроек по заголовку (для фишек с одинаковыми подписями)."""
        return self.pg.locator("#setBody > div").filter(has=self.pg.locator(".cap", has_text=label))

    def chip(self, label, section=None):
        scope = self.section(section) if section else self.pg.locator("#setBody")
        # точное совпадение: «5m» не должно ловить «15m»
        loc = scope.locator(".chip").filter(has_text=re.compile("^" + re.escape(label) + "$"))
        assert loc.count() == 1, f"фишка «{label}» найдена {loc.count()} раз"
        loc.first.click()

    def select(self, label, value):
        self.pg.locator("#setBody .row", has_text=label).locator("select").select_option(value)

    def check(self, label, value):
        cb = self.pg.locator("#setBody .row", has_text=label).locator("input[type=checkbox]")
        if cb.is_checked() != value:
            cb.click()

    def ok(self):
        self.pg.click("#setOk")
        self.frame()

    def cancel(self):
        self.pg.locator("#setModal .mf [data-close]").click()
        self.frame()


TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def tfs(items):
    return {i["tf"] for i in items}


def _push(ui, last, mode="ws"):
    ui.js("window.__onStreamData(" + json.dumps({"ts": int(__import__('time').time()), "markupRev": None,
          "live": {"mode": mode, "age": 0.1}, "last": last}).replace('"markupRev": null', '"markupRev": markupRev') + ")")
    ui.frame()

@contextmanager
def manual_fib_case(ui):
    ui.reset("60")
    sym = ui.js("state.sym")
    try:
        ui.js("DRAW.clear()")
        ui.pg.click("#drawBar button[data-act=fibSettings]")
        ui.pg.click("#setReset")
        ui.ok()
        yield
    finally:
        ui.js("closeModals()")
        ui.reset("60", sym)
        ui.js("DRAW.clear(); state.manualFib = clone(MANUAL_FIB_DEFAULTS); localStorage.removeItem('dalchart.drawtpl.v1'); changed()")

def draw_drag(pg, x1, y1, x2, y2):
    pg.mouse.move(x1, y1); pg.mouse.down()
    pg.mouse.move(x2, y2, steps=8); pg.mouse.up()

@contextmanager
def position_case(ui):
    ui.reset("60")
    ui.js("DRAW.clear(); DRAW.setPositionVisibility({long: true, short: true})")
    try:
        yield
    finally:
        ui.js("closeModals(); DRAW.clear(); DRAW.setPositionVisibility({long: true, short: true})")

def position_settings(ui, long, short):
    ui.pg.click("#drawBar button[data-act=posSettings]")
    ui.check("Long", long)
    ui.check("Short", short)
    ui.ok()

def position_point(ui, shape_idx, pt_idx):
    box = ui.pg.locator("#chartWrap").bounding_box()
    c = ui.js(f"(() => {{ const p = DRAW.shapes()[{shape_idx}].pts[{pt_idx}]; return [chart.timeScale().timeToCoordinate(p.t), series.priceToCoordinate(p.p)]; }})()")
    return box["x"] + c[0], box["y"] + c[1]
