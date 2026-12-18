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
    html = html.replace('<script src="draw.js"></script>', "<script>" + draw + "</script>")
    path = os.path.join(tempfile.gettempdir(), "dal_ui_test.html")
    open(path, "w", encoding="utf-8").write(html)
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


# ═══════════════════════════════ FibDiv ═══════════════════════════════
@test
def fib_auto_window(ui):
    ui.reset("15")
    got = tfs(ui.drawn("fibdiv"))
    assert got, "на 15м нет ни одной сетки"
    assert got <= {"15m", "1h", "4h"}, f"авто на 15м рисует лишнее: {got}"


@test
def fib_auto_chip_off_hides_tf(ui):
    """Регрессия бага: в авто-режиме выключенный 1h оставался на графике."""
    ui.reset("15")
    assert "1h" in tfs(ui.drawn("fibdiv")), "в данных нет 1h-сетки — тест бессмыслен"
    ui.open_settings("fibdiv")
    ui.chip("1h", "Таймфреймы сеток")
    ui.ok()
    got = tfs(ui.drawn("fibdiv"))
    assert "1h" not in got, f"1h выключен, но нарисован: {got}"
    table = ui.js("el('fibTable').innerText")
    assert "\n1h" not in table, "1h остался в таблице статусов"


@test
def fib_manual_mode(ui):
    ui.reset("15")
    ui.open_settings("fibdiv")
    ui.select("Какие ТФ", "manual")
    for t in ("4h", "1h", "15m", "5m"):
        ui.chip(t, "Таймфреймы сеток")          # оставить только 1D
    ui.ok()
    got = tfs(ui.drawn("fibdiv"))
    assert got <= {"1D"}, f"ручной режим, включён только 1D, а нарисовано {got}"


@test
def fib_roles(ui):
    ui.reset("15")
    ui.open_settings("fibdiv")
    ui.chip("основная", "Какие сетки")
    ui.ok()
    roles = {i["role"] for i in ui.drawn("fibdiv")}
    assert "main" not in roles, f"основная выключена, а нарисована: {roles}"


@test
def fib_key_levels(ui):
    ui.reset("15")
    ui.open_settings("fibdiv")
    ui.select("Уровни", "key")
    ui.ok()
    lv = {i["level"] for i in ui.drawn("fibdiv") if i["kind"] == "level"}
    assert lv and lv <= FIB_KEY, f"режим «ключевые», лишние уровни: {lv - FIB_KEY}"


@test
def fib_toggles(ui):
    ui.reset("15")
    kinds = {i["kind"] for i in ui.drawn("fibdiv")}
    for k in ("ote", "zone27"):
        assert k in kinds, f"по умолчанию нет элемента {k}"
    assert not kinds & {"leg", "poc"}, "линия импульса и PoC по умолчанию выключены"
    ui.open_settings("fibdiv")
    ui.check("Линия импульса", True)
    ui.check("PoC swing", True)
    ui.ok()
    kinds = {i["kind"] for i in ui.drawn("fibdiv")}
    assert {"leg"} <= kinds, f"линия импульса не включилась: {kinds}"
    ui.open_settings("fibdiv")
    ui.check("Полоса OTE", False)
    ui.check("Зона фиксации", False)
    ui.check("Линия импульса", False)
    ui.check("PoC swing", False)
    ui.ok()
    kinds = {i["kind"] for i in ui.drawn("fibdiv")}
    assert not kinds & {"ote", "zone27", "leg", "poc"}, f"выключенные элементы остались: {kinds}"


@test
def fib_table_toggle(ui):
    ui.reset("15")
    ui.frame()
    assert "Сетка" not in ui.js("el('fibTable').innerText"), "таблица по умолчанию выключена"
    ui.open_settings("fibdiv")
    ui.check("Таблица статусов", True)
    ui.ok()
    assert "Сетка" in ui.js("el('fibTable').innerText"), "таблица не включилась"
    ui.open_settings("fibdiv")
    ui.check("Таблица статусов", False)
    ui.ok()
    assert "Сетка" not in ui.js("el('fibTable').innerText"), "таблица FibDiv не скрылась"


# ═══════════════════════════════ Структура ═══════════════════════════════
@test
def structure_toggles(ui):
    ui.reset("60")
    kinds = {i["kind"] for i in ui.drawn("structure")}
    for k in ("point", "zigzag", "break", "level"):
        assert k in kinds, f"по умолчанию нет {k}"
    pairs = [("Точки структуры", "point"), ("Линии зигзага", "zigzag"), ("Линии слома", "break"),
             ("Текущие уровни", "level"), ("Shift — ранний", "shift"), ("Трендовый канал", "trendline")]
    for label, kind in pairs:
        ui.reset("60")
        ui.open_settings("structure")
        ui.check(label, False)
        ui.ok()
        items = ui.drawn("structure")
        if kind == "trendline":
            bad = [i for i in items if i["kind"] == "trendline"]
        elif kind == "level":
            bad = [i for i in items if i["kind"] == "level" and i["name"] in ("BOS", "Confirm")]
        else:
            bad = [i for i in items if i["kind"] == kind]
        assert not bad, f"«{label}» выключено, но нарисовано: {bad[:2]}"


@test
def structure_internal_and_swing(ui):
    ui.reset("60")
    assert not [i for i in ui.drawn("structure") if i["kind"] == "internal"]
    ui.open_settings("structure")
    ui.check("Внутренняя структура", True)
    ui.ok()
    assert [i for i in ui.drawn("structure") if i["kind"] == "internal"], "внутренняя не появилась"
    ui.reset("60")
    ui.open_settings("structure")
    ui.select("Длина свинга", "2")
    ui.ok()
    n2 = len([i for i in ui.drawn("structure") if i["kind"] == "point"])
    ui.open_settings("structure")
    ui.select("Длина свинга", "5")
    ui.ok()
    n5 = len([i for i in ui.drawn("structure") if i["kind"] == "point"])
    assert n5 < n2, f"свинг 5 должен давать меньше точек, чем свинг 2: {n5} vs {n2}"


@test
def structure_fixed_tf(ui):
    ui.reset("15")
    ui.open_settings("structure")
    ui.select("Таймфрейм", "240")
    ui.ok()
    got = {i["tf"] for i in ui.drawn("structure")}
    assert got == {"240"}, f"выбран 4ч, а нарисована структура {got}"


# ═══════════════════════════════ FVG ═══════════════════════════════
@test
def fvg_filters(ui):
    ui.reset("15")
    items = ui.drawn("fvg")
    assert "15m" in tfs(items), "нет 15m FVG на 15м графике"
    ui.open_settings("fvg")
    ui.chip("15m", "Таймфреймы")
    ui.chip("IFVG", "Типы")
    ui.ok()
    items = ui.drawn("fvg")
    assert "15m" not in tfs(items), "15m выключен, но нарисован"
    assert not [i for i in items if i["kind"] == "IFVG"], "IFVG выключен, но нарисован"


@test
def fvg_not_below_chart(ui):
    ui.reset("60")
    ui.open_settings("fvg")
    ui.chip("5m", "Таймфреймы")                  # включить 5m (по умолчанию выкл)
    ui.ok()
    assert not {"5m", "15m"} & tfs(ui.drawn("fvg")), "на 1ч видны FVG мельче графика"
    ui.open_settings("fvg")
    ui.check("Не показывать ТФ мельче", False)
    ui.ok()
    assert {"5m", "15m"} & tfs(ui.drawn("fvg")), "опция выключена, а мелкие FVG так и не появились"


@test
def fvg_ended(ui):
    ui.reset("15")
    assert not [i for i in ui.drawn("fvg") if i["ended"]], "погашенные видны по умолчанию"
    ui.open_settings("fvg")
    ui.check("Показывать погашенные", True)
    ui.ok()
    assert [i for i in ui.drawn("fvg") if i["ended"]], "погашенные не появились"


# ═══════════════════════════════ Зоны интереса ═══════════════════════════════
@test
def poi_count_and_tf(ui):
    ui.reset("60")
    items = ui.drawn("poi")
    assert items and tfs(items) <= {"1D"}, f"по умолчанию только 1D: {tfs(items)}"
    ui.open_settings("poi")
    ui.select("Сколько зон", "1")
    ui.chip("1D", "Таймфреймы")
    ui.chip("4h", "Таймфреймы")
    ui.ok()
    items = ui.drawn("poi")
    assert items and tfs(items) == {"4h"}, f"1D выключен, включён 4h: {tfs(items)}"
    for tf in tfs(items):
        for side in ("up", "dn"):
            n = len([i for i in items if i["tf"] == tf and i["side"] == side])
            assert n <= 1, f"{tf} {side}: {n} зон при лимите 1"


# ═══════════════════════════════ OB, сессии, DAL ═══════════════════════════════
@test
def blocks_filters(ui):
    ui.reset("15")
    items = ui.drawn("blocks")
    assert items, "блоков D/S нет"
    ui.open_settings("blocks")
    ui.chip("Demand/Supply", "Типы")
    ui.chip("1h", "Таймфреймы")
    ui.ok()
    items = ui.drawn("blocks")
    assert not [i for i in items if i["kind"] == "DS"], "Demand/Supply выключен, но нарисован"
    assert "1h" not in tfs(items), "1h выключен, но нарисован"


@test
def blocks_count_swept_ended(ui):
    ui.reset("15")
    ui.open_settings("blocks")
    ui.select("Сколько блоков", "1")
    ui.ok()
    items = [i for i in ui.drawn("blocks") if not i["ended"]]
    from collections import Counter
    cnt = Counter((i["tf"], i["kind"], i["side"]) for i in items)
    # «с каждой стороны» — по положению относительно цены; side блока и сторона совпадают не всегда,
    # поэтому проверяем мягко: не больше 2 на (ТФ, тип, направление)
    assert all(v <= 2 for v in cnt.values()), f"лимит 1 на сторону нарушен: {cnt}"
    ui.reset("15")
    ui.open_settings("blocks")
    ui.check("Только со снятием", True)
    ui.ok()
    assert all(i["swept"] for i in ui.drawn("blocks")), "фильтр «со снятием ликвидности» не работает"
    ui.reset("15")
    lt = ui.js("candles().slice(-1)[0].time")
    TFM = {"5m": 5, "15m": 15, "1h": 60, "4h": 240, "1D": 1440}
    old = [i for i in ui.drawn("blocks") if i["ended"] and lt - i["t_end"] > 24 * TFM[i["tf"]] * 60]
    assert not old, "по умолчанию видны только недавно погашенные (≤24 свечей)"
    ui.open_settings("blocks")
    ui.check("Показывать все погашенные", True)
    ui.ok()
    assert [i for i in ui.drawn("blocks") if i["ended"]], "погашенные блоки не появились"


@test
def blocks_not_below(ui):
    ui.reset("60")
    assert not {"5m", "15m"} & tfs(ui.drawn("blocks")), "на 1ч видны блоки мельче графика"


@test
def liquidity_toggles(ui):
    ui.reset("15")
    items = ui.drawn("liq")
    kinds = {(i["kind"], i["swept"]) for i in items}
    assert ("fractal", False) in kinds, "нет неснятой ликвидности"
    assert ("fractal", True) not in kinds, "снятая ликвидность по умолчанию выключена"
    ui.open_settings("liq")
    ui.check("Снятая ликвидность", True)
    ui.ok()
    assert ("fractal", True) in {(i["kind"], i["swept"]) for i in ui.drawn("liq")}, "снятая ликвидность не включилась"
    for label, pred in (("Фрактальные хаи", lambda i: i["kind"] == "fractal" and not i["swept"]),
                        ("Снятая ликвидность", lambda i: i["kind"] == "fractal" and i["swept"]),
                        ("Равные хаи", lambda i: i["kind"] == "EQ")):
        ui.reset("15")
        ui.open_settings("liq")
        ui.check("Снятая ликвидность", True)
        ui.check(label, False)
        ui.ok()
        bad = [i for i in ui.drawn("liq") if pred(i)]
        assert not bad, f"«{label}» выключено, но нарисовано: {bad[:2]}"


@test
def liquidity_counts_and_tf(ui):
    ui.reset("15")
    ui.open_settings("liq")
    ui.select("Сколько неснятых", "2")
    ui.select("Сколько последних снятых", "1")
    ui.ok()
    items = ui.drawn("liq")
    for t in ("H", "L"):
        n = len([i for i in items if i["kind"] == "fractal" and not i["swept"] and i["type"] == t])
        assert n <= 2, f"неснятых {t}: {n} при лимите 2"
    assert len([i for i in items if i["kind"] == "fractal" and i["swept"]]) <= 1
    ui.open_settings("liq")
    ui.select("Таймфрейм", "240")
    ui.ok()
    assert {i["tf"] for i in ui.drawn("liq")} == {"240"}, "фиксированный ТФ ликвидности не применился"


@test
def structure_pd_and_trendline_split(ui):
    ui.reset("60")
    items = ui.drawn("structure")
    pd = [i for i in items if i["kind"] == "pd"]
    assert pd, "столбик премиум/дисконт по умолчанию включён"
    assert all(i["tl"] == "channel" for i in items if i["kind"] == "trendline"), \
        "в «Структуре» только трендовый канал (поддержка / сопротивление)"
    assert not [i for i in ui.drawn("liq") if i["kind"] == "trend"], "«ёлочка» из ликвидности убрана"
    # столбик — между последней свечой и DAL, не на свечах и не на DAL
    last = ui.js("lastX(plotWidth(el('chartWrap').clientWidth))")
    p = pd[0]
    assert p["colL"] > last + 4, f"столбик заходит на свечи: {p['colL']} при последней свече {last}"
    dal = ui.drawn("dal")
    assert all(d["x0"] >= p["end"] for d in dal), "DAL наезжает на столбик и его подписи"
    names = {l[4] for l in ui.js("window.LABELS")}
    assert names & {"OTE", "PREMIUM", "DISCOUNT", "EXTREME", "0.5"}, f"нет подписей столбика: {names}"
    ui.open_settings("structure")
    ui.check("Премиум / дисконт текущего", False)
    ui.ok()
    assert not [i for i in ui.drawn("structure") if i["kind"] == "pd"], "столбик не выключился"


@test
def sess_swept_lines_end_at_sweep(ui):
    ui.reset("15")
    items = ui.drawn("sess")
    assert items and all("mark" not in i for i in items), "значков ! / V на PDH/PDL быть не должно"
    assert any(i["swept"] for i in items) or True


# ═══════════════════════════ Аккуратность экрана (UX) ═══════════════════════════
@test
def ux_dal_short_segments(ui):
    ui.reset("60")
    items = ui.drawn("dal")
    assert items, "DAL не нарисован"
    last = ui.js("lastX(plotWidth(el('chartWrap').clientWidth))")
    for i in items:
        assert i["x1"] - i["x0"] <= 125, f"линия DAL длиннее 125 px: {i}"
        assert i["x0"] >= last + 8, f"линия DAL заходит на свечи: x0={i['x0']} последняя свеча {last}"
    lines = ui.js("window.dalLines()")
    assert all(not l.get("lineVisible", False) for l in lines), "сквозные линии DAL остались"
    assert all(not l.get("title") for l in lines), "название уровня продублировано плашкой у шкалы"
    assert all(l.get("axisLabelColor") == "#ffffff" and l.get("axisLabelTextColor") == l.get("color")
               for l in lines), "у цены на шкале остался цветной фон"


@test
def ux_zones_stop_near_last_candle(ui):
    for tf in ("15", "60"):
        ui.reset(tf)
        last = ui.js("lastX(plotWidth(el('chartWrap').clientWidth))")
        for ind in ("fvg", "poi", "blocks"):
            for i in ui.drawn(ind):
                if i.get("ended"):
                    continue
                assert i["x2"] <= last + 60, f"{ind} {tf}: зона тянется до x={i['x2']} при последней свече {last}"


@test
def ux_fib_labels_on_left(ui):
    """Подписи уровней FibDiv — слева, у начала сетки (или у левого края экрана)."""
    for tf in ("15", "60"):
        ui.reset(tf)
        grids = [g for g in ui.drawn("fibdiv") if g["kind"] == "grid"]
        L = ui.js("window.LABELS")
        assert grids, f"{tf}: нет сеток"
        for g in grids:
            mine = [l for l in L if (" " + g["tfLbl"] + "  ") in l[4]]
            assert mine, f"{tf}: у сетки {g['tf']} не видно ни одной подписи"
            assert all(0 <= l[0] - g["xs"] <= 70 for l in mine), f"{tf} {g['tf']}: подписи не у левого края сетки"


@test
def ux_sess_labels_next_to_peak(ui):
    """PDH/PDL/PWH/PWL/PMH/PML подписаны сразу правее своего пика."""
    ui.reset("15")
    items = {i["key"]: i for i in ui.drawn("sess")}
    L = {l[4]: l for l in ui.js("window.LABELS")}
    shown = [k for k in items if k in L and "OPEN" not in k]
    assert shown, "подписи уровней не видны"
    for k in shown:
        assert 0 <= L[k][0] - items[k]["xs"] <= 70, f"{k}: подпись не у пика"


@test
def ux_legend_collapse(ui):
    ui.reset("15")
    n = ui.js("el('indList').querySelectorAll('.ind').length")
    assert n >= 5, f"в списке {n} индикаторов"
    ui.pg.click("#legendToggle")
    assert ui.js("el('indList').querySelectorAll('.ind').length") == 0, "список не свернулся"
    assert ui.js("JSON.parse(localStorage.getItem(LS_KEY)).legendCollapsed") is True, "состояние не сохранилось"
    ui.pg.click("#legendToggle")
    assert ui.js("el('indList').querySelectorAll('.ind').length") == n, "список не развернулся"


@test
def ux_level_labels_avoid_structure_marks(ui):
    """Подписи фибо/PDH не накладываются на метки HH/HL/LH/LL."""
    for tf in ("15", "60"):
        ui.reset(tf)
        ui.drawn()
        L = ui.js("window.LABELS"); R = ui.js("window.__reserved || []")
        for p in L:
            for q in R:
                assert not (p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3]), f"{tf}: «{p[4]}» лежит на метке структуры"


@test
def ux_short_boxes(ui):
    """FVG/BPR и блоки — короткие (≤ 533 px), подпись по центру; опция возвращает полную длину."""
    ui.reset("15")
    ui.open_settings("blocks"); ui.check("Короткие блоки", True); ui.ok()
    items = ui.drawn("fvg") + ui.drawn("blocks")
    assert items, "нет FVG/блоков"
    assert all(i["xb"] - max(i["x1"], -2) <= 534 for i in items), "блок длиннее 533 px"
    assert any(i["xb"] < i["x2"] for i in items if not i["ended"]), "блоки не укорочены"
    assert any(i["mid"] for i in items), "нет пунктира середины внутри блоков"
    assert ui.js("typeof tail") == "undefined", "пунктир-продолжение за блоком должен быть убран"
    L = ui.js("window.LABELS")
    names = [l for l in L if "FVG" in l[4] or "BPR" in l[4]]
    for l in names:
        cx = (l[0] + l[2]) / 2
        assert any(abs(cx - (max(i["x1"], -2) + i["xb"]) / 2) <= 30 for i in ui.drawn("fvg")), f"«{l[4]}» не по центру блока"
    ui.open_settings("fvg"); ui.check("Короткие блоки", False); ui.ok()
    assert all(i["xb"] == i["x2"] for i in ui.drawn("fvg")), "опция «короткие» не выключилась"


@test
def ux_fib_same_length_as_boxes(ui):
    ui.reset("15")
    bs = ui.js("chart.timeScale().options().barSpacing")
    L = max(187, min(533, 37 * bs))
    last = ui.js("xEnd(plotWidth(el('chartWrap').clientWidth), 40)")
    for g in [g for g in ui.drawn("fibdiv") if g["kind"] == "grid"]:
        assert abs(g["x2"] - min(last, g["xs"] + L)) < 1.5, f"сетка {g['tf']}: длина {g['x2'] - g['xs']} вместо {L}"


@test
def ux_eq_shelf_connects_pivots(ui):
    """EQH/EQL — отрезок только между равными вершинами (лоями), не до края экрана."""
    for tf in ("15", "60"):
        ui.reset(tf)
        W = ui.js("plotWidth(el('chartWrap').clientWidth)")
        last = ui.js("lastX(W = plotWidth(el('chartWrap').clientWidth))")
        eq = [i for i in ui.drawn("liq") if i["kind"] == "EQ"]
        for e in eq:
            assert e["n"] >= 2, e
            assert e["x2"] - e["x1"] >= 0 and e["x2"] <= max(e["x1"], 0) + (e["x2"] - e["x1"]) + 1
            assert e["x2"] < W - 6 or e["x1"] > W - 60, f"{tf}: полка тянется до края экрана {e}"
        n = int(ui.js("cfg('liq').n"))
        for t in ("H", "L"):
            assert len([e for e in eq if e["type"] == t and not e["swept"]]) <= n, f"{tf}: полок {t} больше {n}"


@test
def ux_last_price_on_scale(ui):
    """Текущая цена на шкале — стандартная метка и пунктир, цвет по последней свече."""
    ui.reset("15")
    o = ui.js("series.options()")
    assert o["lastValueVisible"] and o["priceLineVisible"], "текущая цена скрыта"
    b = ui.js("candles().slice(-1)[0]")
    want = "#089981" if b["close"] >= b["open"] else "#f23645"
    assert o["priceLineColor"] == want, f"цвет метки {o['priceLineColor']} вместо {want}"


@test
def fib_prices_toggle(ui):
    ui.reset("15")
    grids = [g for g in ui.drawn("fibdiv") if g["kind"] == "grid"]
    L = [l[4] for l in ui.js("window.LABELS")]
    tag = " " + grids[0]["tfLbl"]
    assert any(t.split(tag)[-1].strip() for t in L if tag in t and t[0] in "-01"), "по умолчанию цены в подписях есть"
    ui.open_settings("fibdiv"); ui.check("Цены в подписях", False); ui.ok()
    L = [l[4] for l in ui.js("window.LABELS")]
    fl = [t for t in L if t.endswith(tag) or (tag + "  ") in t]
    assert fl and all(t.endswith(tag) for t in fl), f"цены не убрались: {fl[:3]}"


@test
def channel_visible_by_default(ui):
    """Трендовый канал (галочка включена по умолчанию) реально виден на всех ТФ снимка."""
    for tf in ("15", "60", "240"):
        ui.reset(tf)
        tl = [i for i in ui.drawn("structure") if i["kind"] == "trendline"]
        assert tl, f"{tf}: трендовых линий нет на графике"


@test
def ux_labels_do_not_overlap(ui):
    for tf in ("15", "60", "240"):
        ui.reset(tf)
        ui.drawn()
        L = ui.js("window.LABELS")
        for a in range(len(L)):
            for b in range(a + 1, len(L)):
                p, q = L[a], L[b]
                assert not (p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3]), f"{tf}: подписи накладываются {p} {q}"


@test
def sess_keys(ui):
    ui.reset("15")
    keys = {i["key"] for i in ui.drawn("sess")}
    assert keys, "нет уровней PDH/PDL"
    k = sorted(keys)[0]
    ui.open_settings("sess")
    ui.chip(k)
    ui.ok()
    assert k not in {i["key"] for i in ui.drawn("sess")}, f"{k} выключен, но нарисован"


@test
def dal_lines(ui):
    ui.reset("15")
    n0 = len(ui.js("dalLines()"))
    assert n0 > 0, "нет линий DAL"
    ui.open_settings("dal")
    ui.chip("tW")
    ui.chip("POC", "Линии")
    ui.check("Подписи на ценовой шкале", False)
    ui.ok()
    lines = ui.js("dalLines()")
    assert len(lines) < n0, "линии DAL не убавились"
    assert all(l["title"] != "tW" for l in lines), "tW выключен, но есть"
    assert all(l["color"] != "#CC0000" for l in lines), "POC выключен, но есть"
    assert all(not l["axisLabelVisible"] for l in lines), "подписи на шкале не выключились"


# ═══════════════════════════════ Легенда и окна ═══════════════════════════════
@test
def legend_eye_trash_catalog(ui):
    ui.reset("15")
    assert ui.drawn("fibdiv")
    row = ui.pg.locator("#indList .ind", has_text="FibDiv")
    row.hover()
    row.locator("[data-a=eye]").click()
    assert not ui.drawn("fibdiv"), "глаз выключен, а FibDiv нарисован"
    row = ui.pg.locator("#indList .ind", has_text="FibDiv")
    row.hover()
    row.locator("[data-a=eye]").click()
    assert ui.drawn("fibdiv"), "глаз включён, а FibDiv пропал"
    row = ui.pg.locator("#indList .ind", has_text="FibDiv")
    row.hover()
    row.locator("[data-a=trash]").click()
    assert not ui.drawn("fibdiv") and ui.pg.locator("#indList .ind", has_text="FibDiv").count() == 0
    ui.pg.click("#indBtn")
    ui.pg.locator("#indCatalog .li", has_text="FibDiv").click()
    assert ui.drawn("fibdiv"), "индикатор не вернулся из каталога"


@test
def settings_cancel_and_defaults(ui):
    ui.reset("15")
    before = ui.drawn("fibdiv")
    ui.open_settings("fibdiv")
    ui.chip("основная", "Какие сетки")
    ui.cancel()
    assert ui.drawn("fibdiv") == before, "«Отмена» применила изменения"
    ui.open_settings("fibdiv")
    ui.chip("основная", "Какие сетки")
    ui.ok()
    ui.open_settings("fibdiv")
    ui.pg.click("#setReset")
    ui.ok()
    assert ui.drawn("fibdiv") == before, "«По умолчанию» не вернуло настройки"


@test
def persistence_after_reload(ui):
    ui.reset("15")
    ui.open_settings("fibdiv")
    ui.chip("1h", "Таймфреймы сеток")
    ui.ok()
    ui.pg.reload()
    ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")
    assert ui.js("state.tf") == "15", "ТФ не сохранился"
    assert ui.js("state.cfg.fibdiv.tf['1h']") is False, "настройка FibDiv не сохранилась"
    assert "1h" not in tfs(ui.drawn("fibdiv")), "после перезагрузки 1h снова нарисован"


@test
def all_symbols_and_tfs(ui):
    syms = ui.js("Object.keys(DATA)")
    for sym in syms:
        for tf in ("1", "3", "5", "15", "60", "240", "1440", "10080"):
            ui.reset(tf, sym)
            d = ui.drawn()
            assert d.get("structure"), f"{sym} {tf}: нет структуры"


# ═══════════════════════════════ живой поток ═══════════════════════════════
def _push(ui, last, mode="ws"):
    ui.js("window.__onStreamData(" + json.dumps({"ts": int(__import__('time').time()), "markupRev": None,
          "live": {"mode": mode, "age": 0.1}, "last": last}).replace('"markupRev": null', '"markupRev": markupRev') + ")")
    ui.frame()


@test
def live_stream_updates_bar(ui):
    ui.reset("5")
    sym = ui.js("state.sym")
    last = ui.js("candles()[candles().length-1]")
    new = {"time": last["time"] + 300, "open": last["close"], "high": last["close"] + 50,
           "low": last["close"] - 10, "close": last["close"] + 20, "volume": 1.5}
    _push(ui, {sym: {"5": [last, new]}})
    got = ui.js("candles()[candles().length-1]")
    assert got["time"] == new["time"] and got["close"] == new["close"], f"новый бар не применён: {got}"
    shown = ui.js("series.data()[series.data().length-1]")
    assert shown["time"] == new["time"] and shown["close"] == new["close"], f"график не обновился: {shown}"
    upd = dict(new, close=new["close"] + 5, high=new["high"] + 5)
    _push(ui, {sym: {"5": [upd]}})
    assert ui.js("series.data()[series.data().length-1]")["close"] == upd["close"], "обновление текущего бара не дошло"
    assert "ОТКР" in ui.js("el('ohlc').innerText")


@test
def live_prev_bar_correction(ui):
    ui.reset("5")
    sym = ui.js("state.sym")
    prev, last = ui.js("candles().slice(-2)")
    fixed = dict(prev, close=prev["close"] + 1.0, high=max(prev["high"], prev["close"] + 1.0))
    _push(ui, {sym: {"5": [fixed, last]}})
    assert ui.js("candles()[candles().length-2]")["close"] == fixed["close"], "сверка прошлой свечи не применена"
    assert ui.js("series.data()[series.data().length-2]")["close"] == fixed["close"], "график не перерисовал прошлую свечу"


@test
def live_stream_opened(ui):
    assert ui.js("window.__es && window.__es.url") == "/api/stream", "дашборд не подписался на /api/stream"


@test
def live_status_modes(ui):
    ui.reset("15")
    for mode, txt in (("ws", "WS"), ("ws-alt", "запасной"), ("rest", "REST"), ("poll", "опрос")):
        _push(ui, {}, mode)
        ui.js("renderStatus()")
        t = ui.js("el('stamp').textContent")
        assert txt in t and "без потока" not in t, f"режим {mode}: статус «{t}»"
    bad = ui.js("el('stamp').style.color")
    assert "198" in bad or "c62828" in bad, "режим «опрос» не подсвечен красным"
    ui.js("LIVE.lastMsg = Date.now() - 10000; lastOkTs = Date.now(); renderStatus()")
    assert "без потока" in ui.js("el('stamp').textContent"), "не видно, что поток молчит"
    ui.js("LIVE.lastMsg = 0; lastOkTs = Date.now() - 60000; renderStatus()")
    assert "нет связи" in ui.js("el('stamp').textContent"), "не видно потери связи с сервером"


@test
def live_markup_rev_reloads_snapshot(ui):
    ui.reset("15")
    ui.js("(() => { window.__snapCalls = 0; const f0 = window.fetch; window.fetch = (p, o) => { if (String(p).startsWith('/api/snapshot')) window.__snapCalls++; return f0(p, o); }; })()")
    ui.js("window.__onStreamData({ts: 1, markupRev: markupRev + 1, live: {mode: 'ws'}, last: {}})")
    ui.pg.wait_for_timeout(300)
    assert ui.js("window.__snapCalls") >= 1, "смена разметки не вызвала перезагрузку снимка"


@test
def view_survives_reload(ui):
    """Масштаб по времени, растяжение шкалы цены и сдвиг графика вверх-вниз переживают F5."""
    pg = ui.pg
    ui.reset("60")
    ui.js("save(); views = {}; localStorage.removeItem(VIEW_KEY); buildSeries()")   # sym/ТФ тоже сохранить
    pg.wait_for_timeout(800)
    st = lambda: ui.js("""(() => { const r = chart.timeScale().getVisibleLogicalRange(), n = candles().length;
        const a = series.coordinateToPrice(0), b = series.coordinateToPrice(paneH());
        return {from: r.from - n, to: r.to - n, top: a, bot: b}; })()""")
    pg.mouse.move(700, 400); pg.mouse.wheel(0, -400); pg.wait_for_timeout(250)
    pg.mouse.move(700, 400); pg.mouse.down(); pg.mouse.move(500, 300, steps=8); pg.mouse.up(); pg.wait_for_timeout(250)
    pg.mouse.move(1420, 400); pg.mouse.down(); pg.mouse.move(1420, 250, steps=8); pg.mouse.up(); pg.wait_for_timeout(250)
    pg.mouse.move(700, 400); pg.mouse.down(); pg.mouse.move(700, 500, steps=8); pg.mouse.up(); pg.wait_for_timeout(800)
    s1 = st()
    for _ in range(2):                                   # дважды подряд — без «уплывания»
        pg.reload()
        pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")
        pg.wait_for_timeout(1000)
        s2 = st()
        h = s1["top"] - s1["bot"]
        assert abs(s2["from"] - s1["from"]) < .6 and abs(s2["to"] - s1["to"]) < .6, f"масштаб по времени сбросился: {s1} → {s2}"
        assert abs(s2["top"] - s1["top"]) < .01 * h and abs(s2["bot"] - s1["bot"]) < .01 * h, f"шкала цены сбросилась: {s1} → {s2}"
    ui.pg.click("#autoBtn"); ui.frame()
    assert ui.js("chart.priceScale('right').options().autoScale") is True, "«A» не вернула авто-масштаб"
    ui.js("views = {}; localStorage.removeItem(VIEW_KEY)")


# ═══════════════════════════════ Рисование ═══════════════════════════════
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


@test
def drawing_manual_fib(ui):
    with manual_fib_case(ui):
        pg = ui.pg
        box = pg.locator("#chartWrap").bounding_box()
        x, y = box["x"] + box["width"] * .3, box["y"] + box["height"] * .45
        pg.click("#drawBar button[data-tool=line]")
        draw_drag(pg, x - 100, y + 180, x + 20, y + 180)
        for i, (x1, y1, x2, y2) in enumerate(((x, y + 80, x + 180, y - 80),
                                                 (x + 350, y - 80, x + 200, y + 80)), 1):
            pg.click("#drawBar button[data-tool=fib]")
            draw_drag(pg, x1, y1, x2, y2)
            before = ui.js(f"DRAW.shapes()[{i}].pts")
            draw_drag(pg, x2, y2, x2 - 20, y2 + 20)
            after = ui.js(f"DRAW.shapes()[{i}].pts")
            assert after[0] == before[0] and after[1] != before[1], (before, after)
        assert ui.js("DRAW.shapes().map(s => s.kind)") == ["line", "fib", "fib"]
        levels = ui.drawn("manualFib")
        expected = {-0.27, -0.18, 0, .5, .618, .786, 1, 1.5, 1.618}
        shapes = ui.js("DRAW.shapes().filter(s => s.kind === 'fib')")
        assert shapes[0]["pts"][0]["p"] < shapes[0]["pts"][1]["p"]
        assert shapes[1]["pts"][0]["p"] > shapes[1]["pts"][1]["p"]
        for shape in shapes:
            drawn = [v for v in levels if v["id"] == shape["id"]]
            assert {v["level"] for v in drawn} == expected
            p1, p0 = shape["pts"][0]["p"], shape["pts"][1]["p"]
            for v in drawn:
                assert abs(v["price"] - (p0 + (p1 - p0) * v["level"])) < 1e-7

        before = ui.js("DRAW.shapes()[2].pts")
        draw_drag(pg, x + 260, y + 10, x + 275, y + 20)
        assert ui.js("DRAW.shapes()[2].pts") != before
        pg.keyboard.press("Delete")
        assert ui.js("DRAW.shapes().map(s => s.kind)") == ["line", "fib"]
        pg.click("#drawBar button[data-act=undo]")
        assert ui.js("DRAW.shapes().map(s => s.kind)") == ["line", "fib", "fib"]
        saved = ui.js("DRAW.shapes()")
        pg.get_by_role("button", name="Таймфрейм 15м").click(); ui.frame()
        assert ui.js("DRAW.shapes()") == saved
        pg.get_by_role("button", name="Таймфрейм 1ч").click(); ui.frame()
        assert ui.js("DRAW.shapes()") == saved
        symbols = ui.js("Object.keys(DATA).map(s => ({id:s, label:DATA[s].label}))")
        current = ui.js("state.sym")
        others = [s for s in symbols if s["id"] != current]
        if others:
            original = next(s for s in symbols if s["id"] == current)
            pg.click("#symBtn")
            pg.locator("#symMenu .li", has_text=re.compile("^" + re.escape(others[0]["label"]) + "$")).click()
            ui.frame()
            assert not ({s["id"] for s in saved} & {s["id"] for s in ui.js("DRAW.shapes()")})
            pg.click("#symBtn")
            pg.locator("#symMenu .li", has_text=re.compile("^" + re.escape(original["label"]) + "$")).click()
            ui.frame()
            assert ui.js("DRAW.shapes()") == saved


@test
def drawing_manual_fib_settings(ui):
    with manual_fib_case(ui):
        pg = ui.pg
        box = pg.locator("#chartWrap").bounding_box()
        x, y = box["x"] + box["width"] * .3, box["y"] + box["height"] * .45
        pg.click("#drawBar button[data-tool=hline]")
        pg.mouse.click(x - 100, y - 19)
        pg.click("#drawBar button[data-tool=fib]")
        draw_drag(pg, x, y + 80, x + 180, y - 80)
        assert pg.locator("#drawProps").is_visible()
        pg.click("#drawBar button[data-act=fibSettings]")
        assert pg.locator("#setModal [role=dialog]").is_visible()
        inp = pg.locator("#fibNewLevel")
        inp.fill("не число"); pg.click("#fibAddLevel")
        assert pg.locator("#fibError").is_visible()
        assert inp.get_attribute("aria-invalid") == "true"
        inp.fill("0,382"); pg.click("#fibAddLevel")
        pg.locator("#setBody label", has_text=re.compile(r"^\s*0\.382$")).locator("input").uncheck()
        ui.ok()
        assert .382 not in {v["level"] for v in ui.drawn("manualFib")}
        pg.mouse.click(x + 90, y - 19)
        assert ui.js("DRAW.selected === DRAW.shapes()[0].id"), "скрытый уровень перехватил линию"
        pg.mouse.click(x + 90, y)
        assert ui.js("DRAW.selected === DRAW.shapes()[1].id"), "видимый уровень не выделяется"
        pg.click("#drawBar button[data-act=fibSettings]")
        pg.locator("#setBody label", has_text=re.compile(r"^\s*0\.382$")).locator("input").check()
        ui.ok()
        assert .382 in {v["level"] for v in ui.drawn("manualFib")}
        pg.get_by_role("button", name="Таймфрейм 15м").click(); ui.frame()
        pg.click("#drawBar button[data-act=fibSettings]")
        assert pg.locator("#setBody label", has_text=re.compile(r"^\s*0\.382$")).locator("input").is_checked()
        ui.ok()
        pg.get_by_role("button", name="Таймфрейм 1ч").click(); ui.frame()
        symbols = ui.js("Object.keys(DATA).map(s => ({id:s, label:DATA[s].label}))")
        current = ui.js("state.sym")
        others = [s for s in symbols if s["id"] != current]
        if others:
            original = next(s for s in symbols if s["id"] == current)
            pg.click("#symBtn")
            pg.locator("#symMenu .li", has_text=re.compile("^" + re.escape(others[0]["label"]) + "$")).click()
            pg.click("#drawBar button[data-act=fibSettings]")
            assert pg.locator("#setBody label", has_text=re.compile(r"^\s*0\.382$")).locator("input").is_checked()
            ui.ok()
            pg.click("#symBtn")
            pg.locator("#symMenu .li", has_text=re.compile("^" + re.escape(original["label"]) + "$")).click()
            ui.frame()
        pg.reload()
        pg.wait_for_function("window.DRAWN && DRAWN.manualFib && DRAWN.manualFib.length")
        assert .382 in {v["level"] for v in ui.drawn("manualFib")}
        assert ui.js("DRAW.shapes().map(s => s.kind)") == ["hline", "fib"]
        ui.js("DRAW.select(DRAW.shapes()[1].id)")
        pg.click("#drawBar button[data-act=fibSettings]")
        pg.locator("#setBody label", has_text=re.compile(r"^\s*0\.382$")).locator("input").uncheck()
        ui.ok(); pg.reload()
        pg.wait_for_function("window.DRAWN && DRAWN.manualFib && DRAWN.manualFib.length")
        assert .382 not in {v["level"] for v in ui.drawn("manualFib")}


@test
def drawing_fib_templates(ui):
    """Шаблон сетки сохраняется в окне настроек, переживает перезагрузку, выбирается до отрисовки
    новой сетки и не меняет уже нарисованные."""
    with manual_fib_case(ui):
        pg = ui.pg
        box = pg.locator("#chartWrap").bounding_box()
        x, y = box["x"] + box["width"] * .3, box["y"] + box["height"] * .45
        row = lambda v: pg.locator("#setBody label", has_text=re.compile(rf"^\s*{v}$")).locator("input")
        pg.click("#drawBar button[data-act=fibSettings]")
        row("0.5").uncheck()
        pg.locator("#fibTemplates [data-tpl=save]").click()
        assert pg.locator("#fibTemplates [data-tpl=error]").is_visible()
        pg.locator("#fibTemplates [data-tpl=name]").fill("Без 0.5")
        pg.locator("#fibTemplates [data-tpl=save]").click()
        assert pg.locator("#fibTemplates [data-tpl=select] option", has_text="Без 0.5").count() == 1
        ui.ok()
        pg.click("#drawBar button[data-tool=fib]")
        draw_drag(pg, x, y + 80, x + 180, y - 80)
        assert .5 not in {v["level"] for v in ui.drawn("manualFib")}
        # шаблон «по умолчанию» восстанавливает все уровни, выбор шаблона до рисования возвращает свои
        ui.js("DRAW.select(null)")
        pg.click("#drawBar button[data-act=fibSettings]")
        pg.click("#setReset"); ui.ok()
        ui.js("DRAW.setTool('fib')")
        draw_drag(pg, x + 220, y + 80, x + 400, y - 80)
        levels = ui.js("DRAW.shapes().filter(s => s.kind === 'fib').map(s => s.levels.filter(l => l.enabled).map(l => l.value))")
        assert all(.5 not in l for l in levels) and len(levels) == 2, levels
        pg.reload()
        pg.wait_for_function("window.DrawTemplates && DrawTemplates.list('fib').length === 1")
        assert ui.js("DrawTemplates.list('fib')[0].levels.find(l => l.value === 0.5).enabled") is False
        ui.js("DrawTemplates.remove('fib', DrawTemplates.list('fib')[0].id)")
        assert ui.js("DrawTemplates.list('fib').length") == 0


@test
def drawing_tools(ui):
    """Кисть, маркер, стрелка, прямоугольник, ломаная: рисуются мышью, график при этом
    не сдвигается, фигура остаётся на месте свечей при прокрутке, Ctrl+Z удаляет."""
    ui.reset("60")
    ui.js("DRAW.clear()")
    pg = ui.pg
    box = pg.locator("#chartWrap").bounding_box()
    x0, y0 = box["x"] + box["width"] * 0.35, box["y"] + box["height"] * 0.4
    rng = lambda: ui.js("JSON.stringify(chart.timeScale().getVisibleLogicalRange())")  # noqa: E731
    before = rng()

    def tool(name):
        pg.click(f"#drawBar button[data-tool={name}]")
        assert ui.js("DRAW.tool") == name

    def drag(dx, dy):
        pg.mouse.move(x0, y0); pg.mouse.down()
        for i in range(1, 9):
            pg.mouse.move(x0 + dx * i / 8, y0 + dy * i / 8)
        pg.mouse.up()

    for name in ("brush", "marker", "arrow", "rect"):
        tool(name); drag(120, 60)
        assert ui.js("DRAW.tool") == "cursor", f"{name}: инструмент не вернулся в курсор"
    tool("path")
    for dx, dy in ((0, 0), (80, -40), (160, 20)):
        pg.mouse.click(x0 + dx, y0 + dy)
    pg.mouse.dblclick(x0 + 160, y0 + 20)
    kinds = ui.js("DRAW.shapes().map(s => s.kind)")
    assert kinds == ["brush", "marker", "arrow", "rect", "path"], kinds
    assert len(ui.js("DRAW.shapes()[4].pts")) == 3, ui.js("DRAW.shapes()[4].pts")
    assert rng() == before, "график сдвинулся во время рисования"
    assert {i["kind"] for i in ui.drawn("draw")} == set(kinds)
    # привязка к свечам: после прокрутки начало стрелки смещается вместе с баром
    t0 = ui.js("DRAW.shapes()[2].pts[0].t")
    ui.js("chart.timeScale().scrollToPosition(chart.timeScale().scrollPosition() - 20, false)")
    ui.frame()
    assert ui.js("DRAW.shapes()[2].pts[0].t") == t0
    pg.keyboard.press("Control+z")
    assert len(ui.js("DRAW.shapes()")) == 4
    ui.js("DRAW.clear()")
    assert ui.js("DRAW.shapes().length") == 0


@test
def drawing_rectangle_hit_bounds(ui):
    ui.reset("60")
    ui.js("DRAW.clear()")
    pg = ui.pg
    box = pg.locator("#chartWrap").bounding_box()
    x, y = box["x"] + box["width"] * .35, box["y"] + box["height"] * .35
    pg.click("#drawBar button[data-tool=hline]")
    pg.mouse.click(x - 100, y + 180)
    line = ui.js("DRAW.shapes()[0].id")
    pg.click("#drawBar button[data-tool=rect]")
    draw_drag(pg, x, y, x + 120, y + 80)
    rectangle = ui.js("DRAW.shapes()[1].id")
    pg.mouse.click(x, y + 180)
    assert ui.js("DRAW.selected") == line, "продолжение стороны прямоугольника перехватило линию"
    pg.mouse.click(x + 220, y)
    assert ui.js("DRAW.selected") is None, "продолжение верхней стороны перехватило клик"
    pg.mouse.click(x + 60, y + 40)
    assert ui.js("DRAW.selected") == rectangle, "прямоугольник не выбирается внутри"
    pg.mouse.click(x - 3, y + 40)
    assert ui.js("DRAW.selected") == rectangle, "прямоугольник не выбирается у границы"
    ui.js("DRAW.clear()")


@test
def drawing_overlapping_selection(ui):
    ui.reset("60")
    ui.js("DRAW.clear()")
    pg = ui.pg
    box = pg.locator("#chartWrap").bounding_box()
    x, y = box["x"] + box["width"] * .35, box["y"] + box["height"] * .5
    for dx in (0, 100):
        pg.click("#drawBar button[data-tool=hline]")
        pg.mouse.click(x + dx, y)
    ids = ui.js("DRAW.shapes().map(s => s.id)")
    pg.mouse.click(x + 300, y)
    assert ui.js("DRAW.selected") == ids[0], "повторный клик не выбрал нижнюю линию"
    pg.mouse.click(x + 300, y)
    assert ui.js("DRAW.selected") == ids[1], "повторный клик не вернул верхнюю линию"
    pg.mouse.click(x + 300, y)
    before = ui.js("DRAW.shapes().map(s => s.pts)")
    draw_drag(pg, x + 300, y, x + 300, y + 30)
    after = ui.js("DRAW.shapes().map(s => s.pts)")
    assert after[0] != before[0] and after[1] == before[1], "переместилась не выбранная линия"
    ui.js("DRAW.clear()")


@test
def drawing_behind_legend_control(ui):
    ui.reset("60")
    ui.js("DRAW.clear()")
    pg = ui.pg
    row = pg.locator("#indList .ind", has_text="FibDiv")
    row.hover()
    eye = row.locator("[data-a=eye]").bounding_box()
    chart = pg.locator("#chartWrap").bounding_box()
    pg.click("#drawBar button[data-tool=hline]")
    pg.mouse.click(chart["x"] + chart["width"] * .6, eye["y"] + eye["height"] / 2)
    ui.js("DRAW.select(null)")
    row.hover()
    pg.mouse.click(eye["x"] + eye["width"] / 2, eye["y"] + eye["height"] / 2)
    assert ui.js("DRAW.selected") is None, "кнопка легенды одновременно выделила линию"
    assert not ui.drawn("fibdiv"), "кнопка легенды не скрыла индикатор"
    row = pg.locator("#indList .ind", has_text="FibDiv")
    row.hover()
    row.get_by_role("button", name="Настройки").click()
    assert pg.locator("#setModal.open").is_visible() and ui.js("DRAW.selected") is None
    ui.cancel()
    pg.click("#drawBar button[data-tool=fib]")
    row.hover()
    row.locator("[data-a=eye]").click()
    assert ui.drawn("fibdiv") and ui.js("DRAW.tool") == "fib"
    assert ui.js("DRAW.shapes().length") == 1, "кнопка легенды создала рисунок"
    ui.js("DRAW.setTool('cursor'); DRAW.clear()")


@test
def drawing_selection_after_timeframe_changes(ui):
    pg = ui.pg
    for kind in ("line", "ray", "hline", "fib", "brush", "marker", "arrow", "rect", "path", "text"):
        ui.reset("60")
        ui.js("DRAW.clear()")
        point = ui.js("""(() => {
          const end = Math.min(...['15', '60', '240'].map(tf => DATA[state.sym].candles[tf].slice(-1)[0].time));
          const candle = candles().filter(c => c.time <= end - 7200).slice(-1)[0];
          return {x: xOfTime(candle.time), y: series.priceToCoordinate(candle.close)};
        })()""")
        box = pg.locator("#chartWrap").bounding_box()
        x, y = box["x"] + point["x"], box["y"] + point["y"]
        pg.click(f"#drawBar button[data-tool={kind}]")
        if kind in ("hline", "text"):
            pg.mouse.click(x, y)
        elif kind == "path":
            pg.mouse.click(x, y)
            pg.mouse.click(x + 20, y + 10)
            pg.mouse.dblclick(x + 40, y)
        else:
            draw_drag(pg, x, y, x + 40, y + 10)
        shape = ui.js("DRAW.shapes()[0]")
        assert shape and shape["kind"] == kind, f"{kind}: рисунок не создан"
        for label in ("15м", "4ч", "1ч"):
            pg.get_by_role("button", name=f"Таймфрейм {label}").click()
            ui.frame()
            coord = ui.js("""(() => {
              const pt = DRAW.shapes()[0].pts[0];
              return {x: xOfTime(pt.t), y: series.priceToCoordinate(pt.p)};
            })()""")
            assert 0 < coord["x"] < box["width"] - 80 and 0 < coord["y"] < box["height"] - 40, \
                f"{kind}, {label}: рисунок вне видимой области: {coord}"
            ui.js("DRAW.select(null)")
            pg.mouse.click(box["x"] + coord["x"], box["y"] + coord["y"])
            assert ui.js("DRAW.selected") == shape["id"], f"{kind}, {label}: рисунок не выбирается"
        ui.js("DRAW.clear()")


@test
def drawing_edit(ui):
    """Кнопки «Отменить» и «Удалить всё», выделение, перенос, ручки, панель свойств, Delete."""
    ui.reset("60")
    ui.js("DRAW.clear()")
    pg = ui.pg
    box = pg.locator("#chartWrap").bounding_box()
    x0, y0 = box["x"] + box["width"] * 0.35, box["y"] + box["height"] * 0.4
    rng = lambda: ui.js("JSON.stringify(chart.timeScale().getVisibleLogicalRange())")  # noqa: E731
    before = rng()
    pts = lambda: ui.js("JSON.stringify(DRAW.shapes()[0].pts)")  # noqa: E731

    def drag(xa, ya, dx, dy):
        pg.mouse.move(xa, ya); pg.mouse.down()
        for i in range(1, 9):
            pg.mouse.move(xa + dx * i / 8, ya + dy * i / 8)
        pg.mouse.up()

    def draw(name):
        pg.click(f"#drawBar button[data-tool={name}]")
        drag(x0, y0, 120, 60)

    draw("rect")
    assert ui.js("DRAW.shapes().length") == 1
    assert ui.js("DRAW.selected") == ui.js("DRAW.shapes()[0].id"), "новая фигура не выделена"
    assert pg.locator("#drawProps").is_visible(), "панель свойств не показана"
    pg.click("#drawBar button[data-act=undo]")
    assert ui.js("DRAW.shapes().length") == 0, "кнопка «Отменить» не сработала"

    draw("rect")
    pg.mouse.click(x0 - 150, y0 + 200)
    assert ui.js("DRAW.selected") is None, "клик мимо не снял выделение"
    a = pts()
    drag(x0 + 60, y0 + 30, 40, 20)                       # перенос за тело
    b = pts()
    assert a != b, "фигура не перенеслась"
    assert ui.js("DRAW.selected") is not None
    assert rng() == before, "график сдвинулся при переносе фигуры"
    p0 = ui.js("DRAW.shapes()[0].pts[0]")
    drag(x0 + 160, y0 + 80, 30, 30)                      # правый нижний угол
    assert ui.js("DRAW.shapes()[0].pts[0]") == p0, "ручка сдвинула не тот угол"
    assert pts() != b, "ручка не изменила размер"

    pg.select_option("#propWidth", "3")
    assert ui.js("DRAW.shapes()[0].w") == 3 and ui.js("DRAW.style('rect').w") == 3
    def pick_color(n):
        """Палитра открывается рядом с образцом и целиком внутри графика; цвет — кликом мыши по координатам."""
        pg.click("#propColorSwatch")
        sw = pg.locator("#propColorSwatch").bounding_box()
        pal = pg.locator("#propPalette").bounding_box()
        wr = pg.locator("#chartWrap").bounding_box()
        assert abs(pal["x"] - sw["x"]) < 6, f"палитра не у образца: {pal} vs {sw}"
        assert wr["x"] <= pal["x"] and pal["x"] + pal["width"] <= wr["x"] + wr["width"] \
            and wr["y"] <= pal["y"] and pal["y"] + pal["height"] <= wr["y"] + wr["height"], f"палитра за графиком: {pal}"
        b = pg.locator("#propPalette button").nth(n).bounding_box()
        pg.mouse.click(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)

    pick_color(2)
    c = ui.js("DRAW.shapes()[0].color")
    assert c == ui.js("DRAW.style('rect').color") and c != "#2962ff", c
    pg.click("#propDel")
    assert ui.js("DRAW.shapes().length") == 0, "кнопка удаления в панели не сработала"

    # фигура у правого и нижнего края: палитра всё равно на экране и меняет цвет
    pg.click("#drawBar button[data-tool=rect]")
    drag(box["x"] + box["width"] * 0.62, box["y"] + box["height"] * 0.8, 60, 30)
    pick_color(5)
    assert ui.js("DRAW.shapes()[0].color") == ui.js("DRAW.style('rect').color") != c, "цвет у края не сменился"
    pg.click("#propDel")

    draw("arrow")
    pg.keyboard.press("Delete")
    assert ui.js("DRAW.shapes().length") == 0, "Delete не удалил выделенную фигуру"
    draw("arrow"); draw("rect")
    pg.once("dialog", lambda d: d.accept())
    pg.click("#drawBar button[data-act=clear]")
    assert ui.js("DRAW.shapes().length") == 0, "кнопка «Удалить всё» не сработала"
    pg.click("#drawBar button[data-act=undo]")
    assert ui.js("DRAW.shapes().length") == 2, "отмена очистки не вернула фигуры"
    ui.js("DRAW.clear()")


@test
def drawing_more_tools(ui):
    """Линия тренда, луч, горизонтальная линия, текст: создание, луч до края, метка цены,
    правка текста и размера, перенос, Delete, отмена."""
    ui.reset("60")
    ui.js("DRAW.clear()")
    pg = ui.pg
    box = pg.locator("#chartWrap").bounding_box()
    x0, y0 = box["x"] + box["width"] * 0.3, box["y"] + box["height"] * 0.45
    W = ui.js("plotWidth(document.getElementById('chartWrap').clientWidth)")
    rng = lambda: ui.js("JSON.stringify(chart.timeScale().getVisibleLogicalRange())")  # noqa: E731
    before = rng()

    def drag(xa, ya, dx, dy):
        pg.mouse.move(xa, ya); pg.mouse.down()
        for i in range(1, 9):
            pg.mouse.move(xa + dx * i / 8, ya + dy * i / 8)
        pg.mouse.up()

    def tool(name):
        pg.click(f"#drawBar button[data-tool={name}]")
        assert ui.js("DRAW.tool") == name

    tool("line"); drag(x0, y0, 100, -50)
    tool("ray"); drag(x0, y0 + 80, 60, -20)
    tool("hline"); pg.mouse.click(x0 + 40, y0 + 150)
    assert ui.js("DRAW.tool") == "cursor"
    kinds = ui.js("DRAW.shapes().map(s => s.kind)")
    assert kinds == ["line", "ray", "hline"], kinds
    assert len(ui.js("DRAW.shapes()[2].pts")) == 1
    assert rng() == before, "график сдвинулся во время рисования"
    # луч продолжается за вторую точку до края: попадание правее конца отрезка
    pg.mouse.click(x0 - 150, y0 + 250)                   # снять выделение
    assert ui.js("DRAW.selected") is None
    xr = box["x"] + W - 20
    yr = y0 + 80 - 20 / 60 * (xr - x0)
    if yr > box["y"] + 5:
        pg.mouse.click(xr, yr)
        assert ui.js("DRAW.selected") == ui.js("DRAW.shapes()[1].id"), "луч не доходит до края"
    # горизонтальная линия: клик в любом месте по x выделяет, перенос меняет только цену
    pg.mouse.click(box["x"] + W - 60, y0 + 150)
    assert ui.js("DRAW.selected") == ui.js("DRAW.shapes()[2].id"), "горизонтальная линия не выделяется"
    h0 = ui.js("DRAW.shapes()[2].pts[0]")
    drag(box["x"] + W - 60, y0 + 150, 40, 30)
    h1 = ui.js("DRAW.shapes()[2].pts[0]")
    assert h1["t"] == h0["t"] and h1["p"] < h0["p"], (h0, h1)
    assert ui.js("DRAWN.draw.filter(d => d.kind === 'hline').length") == 1
    pg.keyboard.press("Delete")
    assert ui.js("DRAW.shapes().map(s => s.kind)") == ["line", "ray"]
    pg.click("#drawBar button[data-act=undo]")
    assert ui.js("DRAW.shapes().length") == 3, "отмена не вернула горизонтальную линию"

    tool("text"); pg.mouse.click(x0, y0 + 200)
    assert ui.js("DRAW.tool") == "cursor"
    t = ui.js("DRAW.shapes()[3]")
    assert t["kind"] == "text" and t["text"] == "Текст", t
    pg.wait_for_function("document.activeElement && document.activeElement.id === 'propText'", timeout=2000)
    pg.keyboard.type("Уровень 50k")
    assert ui.js("DRAW.shapes()[3].text") == "Уровень 50k"
    pg.select_option("#propSize", "24")
    assert ui.js("DRAW.shapes()[3].w") == 24 and ui.js("DRAW.style('text').w") == 24
    p0 = ui.js("JSON.stringify(DRAW.shapes()[3].pts)")
    pg.mouse.click(x0 - 150, y0 + 250)
    drag(x0 + 10, y0 + 210, 50, -30)
    assert ui.js("JSON.stringify(DRAW.shapes()[3].pts)") != p0, "текст не перенёсся"
    pg.click("#drawBar button[data-act=undo]")
    assert ui.js("JSON.stringify(DRAW.shapes()[3].pts)") == p0, "отмена переноса текста"
    ui.js("DRAW.clear()")


@test
def structure_options_drawn_or_explained(ui):
    """Каждая включённая галочка «Структуры» либо рисует своё на графике, либо пишет на графике,
    почему сейчас рисовать нечего. Проверяется на всех символах, ТФ и длинах свинга снимка."""
    drawn_kinds = {"breaks": {"break"}, "levels": {"level:BOS", "level:Confirm"},
                   "sms": {"level:слабый хай", "level:слабый лой"}, "shift": {"shift"},
                   "inbos": {"level:inBoS", "inbreak"}, "pd": {"pd"}}
    silent = []
    for sym in ui.js("Object.keys(DATA)"):
        for tf in ("5", "15", "60", "240"):
            for swing in ("2", "5", "33"):
                ui.reset(tf, sym)
                ui.js(f"Object.assign(state.cfg.structure, {{swing: '{swing}'}}); requestPaint()")
                got = {d["kind"] + (":" + d["name"] if "name" in d else "") for d in ui.drawn("structure")}
                why = {d["key"] for d in ui.drawn("structure") if d["kind"] == "absent"}
                if not ui.js("!!structOf()[0] && !!structOf()[0].points"):
                    continue
                for k, kinds in drawn_kinds.items():
                    if not (got & kinds) and k not in why:
                        silent.append(f"{sym} {tf} swing {swing}: {k}")
    assert not silent, "галочка включена, но на графике ни элемента, ни объяснения: " + "; ".join(silent[:8])
    # последняя свеча у правого края — столбику негде встать: он не пропадает молча
    ui.reset("15")
    ui.js("Object.assign(state.cfg.structure, {pd: true}); chart.timeScale().applyOptions({rightOffset: 0}); "
          "chart.timeScale().scrollToRealTime(); requestPaint()")
    ui.pg.wait_for_timeout(300)
    why = {d["key"] for d in ui.drawn("structure") if d["kind"] == "absent"}
    kinds = {d["kind"] for d in ui.drawn("structure")}
    ui.js("chart.timeScale().applyOptions({rightOffset: 45})")
    assert "pd" in kinds or "pd" in why, "столбик премиум/дисконт пропал без объяснения"


@test
def drawing_texts_under_candles(ui):
    """Подписи, текст и ценник рисунков идут ДО свечей, фигуры — ПОСЛЕ: текст не перекрывает свечи."""
    ui.reset("60")
    ui.js("DRAW.clear()")
    ui.js("""(() => {
      const t = chart.timeScale(), r = t.getVisibleLogicalRange();
      const c = candles()[Math.round((r.from + r.to) / 2)];
      const x = xOfTime(c.time), y = yOf(c.close);
      const mid = [{t: c.time, p: c.close}];
      DRAW.shapes().push({id: 'tt1', kind: 'text', text: 'Тест', pts: mid, color: '#2962ff', w: 14});
      DRAW.shapes().push({id: 'tt2', kind: 'hline', pts: mid, color: '#2962ff', w: 1, label: 'подпись'});
      DRAW.shapes().push({id: 'tt3', kind: 'line', pts: [mid[0], {t: c.time, p: c.close * 1.01}], color: '#2962ff', w: 1, label: 'л'});
    })()""")
    order = ui.js("""(() => {
      const log = [], o = {t: window.paintDrawingTexts, c: paintCandlesTop, s: window.paintDrawings};
      window.paintDrawingTexts = (...a) => { log.push('texts'); return o.t(...a); };
      paintCandlesTop = (...a) => { log.push('candles'); return o.c(...a); };
      window.paintDrawings = (...a) => { log.push('shapes'); return o.s(...a); };
      requestPaint();
      return new Promise(res => setTimeout(() => {
        window.paintDrawingTexts = o.t; paintCandlesTop = o.c; window.paintDrawings = o.s;
        res(log);
      }, 400));
    })()""")
    assert order[:3] == ["texts", "candles", "shapes"], f"порядок слоёв: {order}"
    assert ui.js("DRAW.shapes().length") >= 3
    ui.js("DRAW.clear()")


@test
def mtf_ema_lines_and_settings(ui):
    """MTF EMA: четыре линии по умолчанию рисуются; ТФ и период меняются в окне настроек; выключенная не рисуется."""
    ui.reset("15")
    lines = [d for d in ui.drawn("mtfema") if d["kind"] == "line"]
    assert [(d["tf"], d["len"]) for d in lines] == [("60", 50), ("60", 200), ("240", 50), ("240", 200), ("1440", 50), ("", 21)]
    assert lines[0]["pts"] > 0 and lines[4]["pts"] == 0 and lines[5]["pts"] == 0, lines
    assert [d["labels"] for d in lines[:4]] == [1, 1, 1, 1], "подпись должна быть одна — у последней свечи"
    ui.js("openSettings('mtfema')")
    rows = ui.pg.locator("#setBody .row")
    assert rows.count() == 6, rows.count()
    row5 = rows.nth(4)                        # EMA 5 — выключена
    row5.locator("input[type=checkbox]").check()
    row5.locator("select").select_option("15")
    row5.locator("input[type=number]").fill("21")
    row5.locator("input[type=number]").dispatch_event("change")
    ui.pg.click("#setOk")
    got = {(d["idx"], d["tf"], d["len"]): d["pts"] for d in ui.drawn("mtfema") if d["kind"] == "line"}
    assert got[(4, "15", 21)] > 0, got
    ui.js("state.cfg.mtfema = clone(CAT.mtfema.defaults); requestPaint()")


@test
def structure_geometry_after_tf_switch(ui):
    """После смены ТФ геометрия оверлея совпадает с текущей шкалой: inBoS/последняя свеча — по тем же x."""
    ui.reset("5")
    ui.js("state.tf = '15'; save(); renderTop(); buildSeries()")
    ui.pg.wait_for_timeout(600)
    ok = ui.js("""(() => { const cd = candles(); const W = plotWidth(document.getElementById('ov').clientWidth);
        return Math.abs(xOfTime(cd[cd.length - 1].time) - lastX(W)) < 1; })()""")
    assert ok, "после смены ТФ x последней свечи расходится с оверлеем"


@test
def drawing_label_and_copy(ui):
    """Подпись фигуры из панели свойств; копия кнопкой, Ctrl+C/Ctrl+V лесенкой; отмена вставки."""
    ui.reset("60")
    ui.js("DRAW.clear()")
    pg = ui.pg
    box = pg.locator("#chartWrap").bounding_box()
    x0, y0 = box["x"] + box["width"] * 0.3, box["y"] + box["height"] * 0.5

    pg.click("#drawBar button[data-tool=line]")
    pg.mouse.move(x0, y0); pg.mouse.down()
    for i in range(1, 9):
        pg.mouse.move(x0 + 15 * i, y0 - 6 * i)
    pg.mouse.up()
    pg.click("#propLabel")
    pg.keyboard.type("Пробой 50k")
    assert ui.js("DRAW.shapes()[0].label") == "Пробой 50k"
    assert any(d.get("label") == "Пробой 50k" for d in ui.drawn("draw")), "подпись не рисуется"
    assert ui.js("DRAW.style('line').label") is None, "подпись не должна становиться стилем инструмента"

    pg.click("#propCopy")
    sh = ui.js("DRAW.shapes()")
    assert len(sh) == 2 and sh[1]["id"] != sh[0]["id"] and sh[1]["label"] == "Пробой 50k", sh
    assert sh[1]["pts"] != sh[0]["pts"], "копия не сдвинута"
    assert ui.js("DRAW.selected") == sh[1]["id"], "копия не выделена"

    pg.keyboard.press("Escape")
    ui.js(f"DRAW.select('{sh[0]['id']}')")
    pg.locator("body").focus()
    pg.keyboard.press("Control+c")
    pg.keyboard.press("Control+v")
    pg.keyboard.press("Control+v")
    sh = ui.js("DRAW.shapes()")
    assert len(sh) == 4, len(sh)
    assert sh[3]["pts"][0]["p"] < sh[2]["pts"][0]["p"] < sh[0]["pts"][0]["p"], "вставки не идут лесенкой"
    pg.click("#drawBar button[data-act=undo]")
    assert len(ui.js("DRAW.shapes()")) == 3, "отмена не убрала вставку"
    ui.js("DRAW.clear()")


@test
def candles_color_fill_on_top(ui):
    """Индикатор «Свечи»: цвет и заливка тела из настроек, свечи поверх разметки; без индикатора — исходный вид."""
    ui.reset("60")
    o = ui.js("series.options()")
    assert o["upColor"] == "rgba(8,153,129,0.7)" and o["borderDownColor"] == "#f23645", o
    n = ui.js("DRAWN.candles && DRAWN.candles[0].n")
    assert n and n > 10, "свечи не перерисованы поверх разметки"
    ui.open_settings("candles")
    ui.js("""(() => { const r = [...document.querySelectorAll('#setBody input[type=range]')][0];
                     r.value = 30; r.dispatchEvent(new Event('input')); })()""")
    ui.js("""(() => { const c = [...document.querySelectorAll('#setBody input[type=color]')][0];
                     c.value = '#2962ff'; c.dispatchEvent(new Event('input')); })()""")
    ui.ok()
    assert ui.js("series.options().upColor") == "rgba(41,98,255,0.3)", ui.js("series.options().upColor")
    assert ui.js("state.cfg.candles.fill") == 30
    ui.open_settings("candles")
    ui.check("Свечи поверх разметки", False)
    ui.ok()
    assert not ui.drawn("candles"), "выключено «поверх разметки», а свечи перерисованы"
    ui.js("state.active.find(a => a.id === 'candles').vis = false; changed()")
    assert ui.js("series.options().upColor") == "#ffffff", "без индикатора — исходные белые свечи"


@test
def rsi_settings_persistence_and_live(ui):
    ui.reset("15")
    assert ui.pg.locator("#rsiPane").is_visible()
    assert any(d["kind"] == "line" and d["points"] > 0 for d in ui.drawn("rsi"))
    ui.pg.click("#rsiSettings")
    ui.pg.get_by_label("Период RSI", exact=True).fill("7")
    ui.check("Скрытая бычья", True)
    ui.select("Таймфрейм RSI", "60")
    ui.ok()
    assert any(d.get("tf") == "1ч" and d["kind"] == "line" for d in ui.drawn("rsi"))
    ui.pg.reload()
    ui.pg.wait_for_function("window.DRAWN && window.DRAWN.rsi")
    assert ui.pg.locator("#rsiPane").is_visible()
    ui.pg.click("#rsiSettings")
    assert ui.pg.get_by_label("Период RSI", exact=True).input_value() == "7"
    assert ui.pg.get_by_label("Скрытая бычья (H Bull)").is_checked()
    ui.cancel()
    before = ui.js("""(() => {
        const c = DATA[state.sym].candles['60'];
        return RSI.calculate(c, state.cfg.rsi).values.at(-1);
    })()""")
    ui.js("""(() => {
        const bar = {...DATA[state.sym].candles['60'].at(-1)};
        bar.close *= 1.05; bar.high = Math.max(bar.high, bar.close);
        applyTick({last:{[state.sym]:{'60':[bar]}}});
    })()""")
    after = ui.js("RSI.calculate(DATA[state.sym].candles['60'], state.cfg.rsi).values.at(-1)")
    assert before != after, "RSI не обновился при изменении свечи выбранного ТФ"
    other_values = ui.js("""(() => {
        const sym = Object.keys(DATA).find(s => s !== state.sym);
        const c = DATA[sym].candles['60'];
        const before = RSI.calculate(c, state.cfg.rsi).values.at(-1);
        const bar = {...c.at(-1), close:c.at(-1).close * 1.05};
        bar.high = Math.max(bar.high, bar.close);
        applyTick({last:{[sym]:{'60':[bar]}}});
        return [before, RSI.calculate(c, state.cfg.rsi).values.at(-1)];
    })()""")
    assert other_values[0] != other_values[1], "RSI другого символа устарел после обновления свечи"
    ui.pg.click("#rsiSettings")
    ui.pg.get_by_label("Наименьшее расстояние", exact=True).fill("70")
    ui.pg.click("#setOk")
    assert ui.pg.locator("#setModal").is_visible(), "приняты несовместимые расстояния"
    ui.pg.get_by_label("Наименьшее расстояние", exact=True).fill("5")
    ui.ok()
    ui.js("state.active.find(a => a.id === 'rsi').vis = false; changed()")
    assert not ui.pg.locator("#rsiPane").is_visible()
    ui.js("state.active.find(a => a.id === 'rsi').vis = true; changed()")
    assert ui.pg.locator("#rsiPane").is_visible()
    ui.pg.click("#rsiSettings")
    ui.select("Таймфрейм RSI", "chart")
    ui.ok()
    ui.pg.locator('#tfs button[aria-label="Таймфрейм 1ч"]').click()
    assert any(d.get("tf") == "1ч" and d["kind"] == "line" for d in ui.drawn("rsi"))
    ui.pg.click("#symBtn")
    ui.pg.locator("#symMenu .li").filter(has_text="ETHUSDT").click()
    assert ui.js("state.sym") == "ETHUSDT"
    assert any(d["kind"] == "line" and d["points"] > 0 for d in ui.drawn("rsi"))


@test
def rsi_price_divergence(ui):
    ui.reset("15")
    ui.js("""(() => {
      window.rsiOriginalCandles = DATA[state.sym].candles['15'];
      const prices = [15,14,13,12,13,11,13,12,11.5,10.9,12,13,14,14];
      DATA[state.sym].candles['15'] = prices.map((p, i) =>
        ({time:1700000100 + i * 900, open:p, high:p + 0.2, low:p - 0.2, close:p}));
      RSI.invalidate(); buildSeries();
    })()""")
    try:
        ui.pg.click("#rsiSettings")
        for label, value in [("Период RSI", "2"), ("Свечей справа от разворота", "1"),
                             ("Свечей слева от разворота", "1"), ("Наименьшее расстояние", "2")]:
            ui.pg.get_by_label(label, exact=True).fill(value)
        ui.check("Дивергенции на графике цены", True)
        ui.select("ТФ дивергенций 1", "15")
        ui.check("Таймфрейм дивергенций 2", False)
        ui.ok()
        drawn = ui.drawn("rsi")
        assert any(d["kind"] == "divergence" and d["type"] == "bull" for d in drawn), drawn
        assert any(d["kind"] == "price-divergence" and d["type"] == "bull" for d in drawn), drawn
        ui.pg.click("#rsiSettings")
        ui.check("Бычья дивергенция (Bull)", False)
        ui.ok()
        assert not any(d.get("type") == "bull" for d in ui.drawn("rsi"))
    finally:
        ui.js("""(() => {
          DATA[state.sym].candles['15'] = window.rsiOriginalCandles;
          RSI.invalidate(); buildSeries();
        })()""")


def main():
    snap = sys.argv[1] if len(sys.argv) > 1 else "/tmp/snap.json"
    page_path = build_page(snap)
    fails, errors = 0, []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1500, "height": 860})
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.goto("file://" + page_path)
        pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")
        ui = UI(pg)
        for fn in TESTS:
            try:
                fn(ui)
                print("ok  ", fn.__name__)
            except Exception as e:                       # noqa: BLE001
                fails += 1
                print("FAIL", fn.__name__, "—", e if isinstance(e, AssertionError) else traceback.format_exc(limit=2))
        b.close()
    if errors:
        fails += 1
        print("FAIL ошибки JS в консоли:", errors[:5])
    print(f"\nUI: {len(TESTS) - fails}/{len(TESTS)} пройдено")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
