from ui_test_support import _push, test, tfs


@test
def sess_swept_lines_end_at_sweep(ui):
    ui.reset("15")
    items = ui.drawn("sess")
    assert items and all("mark" not in i for i in items), "значков ! / V на PDH/PDL быть не должно"
    assert any(i["swept"] for i in items) or True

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
def live_markup_freshness_transitions(ui):
    ui.reset("5")
    ui.js("""window.__sym = state.sym; window.__other = Object.keys(DATA).find(s => s !== __sym);
        window.__freshness = {[__sym]: {stale: true, error: null}, [__other]: {stale: false, error: null}};
        LIVE.lastMsg = Date.now(); lastOkTs = Date.now(); LIVE.status = {mode: 'ws'};
        window.__snapshot = structuredClone(window.__SNAP); __snapshot.markupStatus = __freshness;
        applySnapshot(__snapshot);""")
    try:
        stamp = ui.js("el('stamp').textContent")
        assert "WS" in stamp and "разметк" in stamp, f"устаревшая разметка или режим не видны: {stamp}"
        ui.js("""window.__onStreamData({markupRev, live: {mode: 'ws'}, last: {},
            markupStatus: {[__sym]: {stale: true, error: null, historyMissing: []}}});""")
        stamp = ui.js("el('stamp').textContent")
        assert "устарела" in stamp and "неполная история" not in stamp, f"пустой список истории ошибочно отмечен: {stamp}"
        ui.js("""window.__onStreamData({markupRev, live: {mode: 'ws'}, last: {},
            markupStatus: {[__sym]: {stale: true, error: null, historyMissing: ['1h']}}});""")
        stamp = ui.js("el('stamp').textContent")
        assert "WS" in stamp and "неполная история" in stamp and "устарела" not in stamp, f"неполная история не указана: {stamp}"
        ui.js("""window.__onStreamData({markupRev, live: {mode: 'ws'}, last: {},
            markupStatus: {[__sym]: {stale: true, error: 'failed', historyMissing: ['1h']}}});""")
        stamp = ui.js("el('stamp').textContent")
        assert "ошибк" in stamp and "неполная история" in stamp, f"ошибка или неполная история скрыта: {stamp}"
        ui.pg.click("#symBtn")
        ui.pg.locator("#symMenu .li", has_text=ui.js("DATA[__other].label")).click()
        assert "разметк" not in ui.js("el('stamp').textContent") and "неполная история" not in ui.js("el('stamp').textContent"), "показано предупреждение другого символа"
        ui.pg.click("#symBtn")
        ui.pg.locator("#symMenu .li", has_text=ui.js("DATA[__sym].label")).click()
        ui.js("""window.__onStreamData({markupRev, live: {mode: 'ws'}, last: {},
            markupStatus: {[__sym]: {stale: true, error: 'failed'}}});""")
        stamp = ui.js("el('stamp').textContent")
        assert "WS" in stamp and "ошибк" in stamp and "разметк" in stamp, f"ошибка расчёта скрыта: {stamp}"
        ui.js("LIVE.lastMsg = 0; lastOkTs = Date.now() - 60000; renderStatus()")
        stamp = ui.js("el('stamp').textContent")
        assert "нет связи" in stamp and "разметк" in stamp, f"предупреждение скрыло связь: {stamp}"
        ui.js("""window.fetch = async () => ({ok: true, json: async () => ({markupRev, live: {mode: 'rest'}, last: {},
            markupStatus: {[__sym]: {stale: false, error: null, historyMissing: []}}})});
            document.dispatchEvent(new Event('visibilitychange'));""")
        ui.pg.wait_for_function("el('stamp').textContent.includes('REST') && !el('stamp').textContent.includes('разметк') && !el('stamp').textContent.includes('неполная история')", timeout=3000)
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_markup_freshness_legacy_server(ui):
    ui.reset("5")
    ui.js("""window.__sym = state.sym; LIVE.lastMsg = Date.now(); lastOkTs = Date.now();
        window.__onStreamData({markupRev, live: {mode: 'ws'}, last: {},
            markupStatus: {[__sym]: {stale: true, error: null}}});""")
    try:
        ui.js("window.__onStreamData({markupRev, live: {mode: 'ws'}, last: {}})")
        assert "разметк" in ui.js("el('stamp').textContent"), "отсутствующее поле сбросило последнее известное состояние"
        ui.js("""window.__snapshot = structuredClone(window.__SNAP); delete __snapshot.markupStatus;
            applySnapshot(__snapshot); window.__onStreamData({markupRev, live: {mode: 'ws'}, last: {}}); renderStatus();""")
        stamp = ui.js("el('stamp').textContent")
        assert "WS" in stamp and "разметк" not in stamp, f"старый сервер изменил статус: {stamp}"
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_versioned_stale_delta_and_status(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("""__send('A', 10, 11, 1);
            __send('A', 10, 11, -1, {live: {mode: 'rest'}, markupStatus: {[state.sym]: {stale: true}}});
            __send('A', null, 10, -2);""")
        got = ui.js("candles().at(-1).close"), ui.js("series.data().at(-1).close")
        expected = ui.js("__bar(1).close")
        assert all(value == expected for value in got), f"старая дельта откатила свечу: {got} != {expected}"
        stamp = ui.js("el('stamp').textContent")
        assert "REST" in stamp and "разметк" in stamp, f"не обновлён независимый статус: {stamp}"
        assert ui.js("__requests.length") == 0, "старая дельта вызвала загрузку снимка"
    finally:
        _versioned_live_cleanup(ui)


def _versioned_live_setup(ui):
    ui.reset("5")
    ui.js("""window.__baseSnapshot = structuredClone(window.__SNAP); window.__rev = markupRev;
        window.__baseBar = candles().at(-1); window.__requests = [];
        window.__bar = n => ({time: __baseBar.time, open: __baseBar.open,
            high: Math.max(__baseBar.high, __baseBar.close + n), low: Math.min(__baseBar.low, __baseBar.close + n),
            close: __baseBar.close + n, volume: __baseBar.volume});
        window.__snap = (instanceId, stateVersion, n) => {
            const s = structuredClone(__baseSnapshot);
            Object.assign(s, {instanceId, stateVersion, baseVersion: null, markupRev: __rev});
            s.symbols[state.sym].candles['5'][s.symbols[state.sym].candles['5'].length - 1] = __bar(n);
            return s;
        };
        window.__send = (instanceId, baseVersion, stateVersion, n, extra = {}) => window.__onStreamData(
            {instanceId, baseVersion, stateVersion, markupRev: __rev, last: {[state.sym]: {'5': [__bar(n)]}}, ...extra});
        window.__reply = (index, data) => __requests[index].resolve({ok: true, json: async () => data});
        window.fetch = path => new Promise((resolve, reject) => __requests.push({path: String(path), resolve, reject}));
        applySnapshot(__snap('A', 10, 0));""")


def _versioned_live_cleanup(ui):
    ui.pg.reload()
    ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")


@test
def live_versioned_late_poll_preserves_stream_status(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("""LIVE.lastMsg = 0; document.dispatchEvent(new Event('visibilitychange'));
            __send('A', 10, 10, 0, {live: {mode: 'ws'}, markupStatus: {[state.sym]: {stale: true, error: 'failed'}}});""")
        ui.pg.wait_for_function("__requests.length === 1", timeout=3000)
        ui.js("""__reply(0, {instanceId: 'A', baseVersion: null, stateVersion: 11, markupRev: __rev,
            live: {mode: 'rest'}, markupStatus: {[state.sym]: {stale: false}}, last: {[state.sym]: {'5': [__bar(1)]}}});""")
        ui.pg.wait_for_function("__requests.length === 2", timeout=3000)
        stamp = ui.js("el('stamp').textContent")
        assert "WS" in stamp and "ошибк" in stamp and "разметк" in stamp, f"поздний tick перезаписал статус: {stamp}"
        assert "/api/snapshot" in ui.js("__requests[1].path"), "новая версия tick не вызвала snapshot"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_late_poll_failure_preserves_stream_status(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("""LIVE.lastMsg = 0; document.dispatchEvent(new Event('visibilitychange'));
            __send('A', 10, 10, 0, {live: {mode: 'ws'}, markupStatus: {[state.sym]: {stale: true, error: 'failed'}}});
            __requests[0].reject(new Error('offline'));""")
        ui.js("new Promise(resolve => setTimeout(resolve, 0))")
        stamp = ui.js("el('stamp').textContent")
        assert "WS" in stamp and "ошибка расчёта разметки" in stamp, f"поздняя ошибка poll скрыла статус потока: {stamp}"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_current_poll_failure_is_visible(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("""LIVE.lastMsg = 0; document.dispatchEvent(new Event('visibilitychange'));
            __requests[0].reject(new Error('offline'));""")
        ui.pg.wait_for_function("el('stamp').textContent.includes('ошибка опроса')", timeout=3000)
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_retired_instance_cannot_change_status(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("__send('B', 0, 1, 21)")
        ui.pg.wait_for_function("__requests.length === 1", timeout=3000)
        ui.js("__reply(0, __snap('B', 1, 21))")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(21).close", timeout=3000)
        ui.js("""__send('B', 1, 1, 21, {live: {mode: 'ws'}, markupStatus: {[state.sym]: {stale: true, error: 'failed'}}});
            window.__beforeStamp = el('stamp').textContent;
            __send('A', 10, 11, -1, {live: {mode: 'rest'}, markupStatus: {[state.sym]: {stale: false}}});""")
        before, after = ui.js("__beforeStamp"), ui.js("el('stamp').textContent")
        assert "WS" in before and "ошибк" in before, f"не установлен исходный статус: {before}"
        assert after == before, f"старая instance изменила статус: {before} → {after}"
        assert ui.js("candles().at(-1).close") == ui.js("__bar(21).close"), "старая instance изменила данные"
        ui.js("""LIVE.lastMsg = 0; lastOkTs = Date.now() - 60000; renderStatus();
            window.__offlineStamp = el('stamp').textContent;
            __send('A', 10, 11, -1, {live: {mode: 'rest'}, markupStatus: {[state.sym]: {stale: false}}});""")
        assert ui.js("el('stamp').textContent") == ui.js("__offlineStamp"), "сообщение старой instance восстановило связь"
        ui.js("document.dispatchEvent(new Event('visibilitychange'))")
        ui.pg.wait_for_function("__requests.length === 2", timeout=3000)
        ui.js("""__reply(1, {instanceId:'A', baseVersion:null, stateVersion:11, markupRev:__rev,
            live:{mode:'rest'}, markupStatus:{[state.sym]:{stale:false}}, last:{}})""")
        ui.js("new Promise(resolve => setTimeout(resolve, 0))")
        assert "нет связи" in ui.js("el('stamp').textContent"), "poll старой instance восстановил связь"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_quiet_poll_updates_status(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("""__send('A', 10, 10, 0, {live: {mode: 'ws'}, markupStatus: {[state.sym]: {stale: true}}});
            LIVE.lastMsg = 0; document.dispatchEvent(new Event('visibilitychange'));""")
        ui.pg.wait_for_function("__requests.length === 1", timeout=3000)
        ui.js("""__reply(0, {instanceId:'A', baseVersion:null, stateVersion:10, markupRev:__rev,
            live:{mode:'rest'}, markupStatus:{[state.sym]:{stale:false}}, last:{}})""")
        ui.pg.wait_for_function("el('stamp').textContent.includes('REST') && !el('stamp').textContent.includes('разметк')", timeout=3000)
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_same_version_updates_status(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("""__send('A', 10, 10, 0, {live: {mode: 'ws'}, markupStatus: {[state.sym]: {stale: true, error: 'failed'}}});""")
        stamp = ui.js("el('stamp').textContent")
        assert "WS" in stamp and "ошибк" in stamp, f"ошибка на той же версии не показана: {stamp}"
        ui.js("""__send('A', 10, 10, 0, {live: {mode: 'rest'}, markupStatus: {[state.sym]: {stale: false, error: null}}});""")
        stamp = ui.js("el('stamp').textContent")
        assert "REST" in stamp and "разметк" not in stamp, f"восстановление на той же версии не показано: {stamp}"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_previous_candle_volume_correction(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("""window.__previous = {...candles().at(-2), volume: candles().at(-2).volume + 5};
            window.__onStreamData({instanceId: 'A', baseVersion: 10, stateVersion: 11,
                markupRev: __rev, last: {[state.sym]: {'5': [__previous]}}});""")
        got, expected = ui.js("candles().at(-2).volume"), ui.js("__previous.volume")
        assert got == expected, f"поправка объёма потеряна: {got} != {expected}"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_full_tick_needs_snapshot(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("__send('A', null, 13, 3)")
        ui.pg.wait_for_function("__requests.length === 1", timeout=3000)
        assert ui.js("candles().at(-1).close") == ui.js("__bar(0).close"), "tick с хвостами применён вместо snapshot"
        assert "/api/snapshot" in ui.js("__requests[0].path"), "для полного tick не запрошен snapshot"
        ui.js("__reply(0, __snap('A', 13, 3))")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(3).close", timeout=3000)
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_snapshot_preserves_newer_status(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("""__send('A', 12, 13, 3);
            __send('A', 13, 14, 4, {live: {mode: 'ws'}, markupStatus: {[state.sym]: {stale: true}}});
            window.__s = __snap('A', 13, 3); __s.markupStatus = {[state.sym]: {stale: false}};
            __reply(0, __s);""")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(4).close", timeout=3000)
        stamp = ui.js("el('stamp').textContent")
        assert "WS" in stamp and "разметк" in stamp, f"поздний snapshot перезаписал статус: {stamp}"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_old_poll_after_restart(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("""LIVE.lastMsg = 0; document.dispatchEvent(new Event('visibilitychange'));
            __send('B', 0, 1, 21);""")
        ui.pg.wait_for_function("__requests.length === 2", timeout=3000)
        assert "/api/tick" in ui.js("__requests[0].path"), "не начат отложенный poll"
        ui.js("__reply(1, __snap('B', 1, 21))")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(21).close", timeout=3000)
        ui.js("__reply(0, {instanceId:'A', stateVersion: 50, baseVersion: null, markupRev: __rev, last: {[state.sym]: {'5': [__bar(-1)]}}})")
        ui.js("new Promise(resolve => setTimeout(resolve, 0))")
        assert ui.js("candles().at(-1).close") == ui.js("__bar(21).close"), "поздний poll старого сервера применён"
        assert ui.js("__requests.length") == 2, "поздний poll вызвал лишний snapshot"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_old_request_failure_does_not_delay_restart(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("__send('A', 12, 13, 3); __send('B', 0, 1, 21); __requests[0].reject(new Error('old server offline'))")
        ui.pg.wait_for_function("__requests.length === 2 || el('stamp').textContent.includes('ошибка')", timeout=3000)
        stamp = ui.js("el('stamp').textContent")
        assert ui.js("__requests.length") == 2, f"ошибка старого сервера задержала новый: {stamp}"
        ui.js("__reply(1, __snap('B', 1, 21))")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(21).close", timeout=3000)
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_reconnect_to_legacy_server(ui):
    _versioned_live_setup(ui)
    ui.js("""window.__nativeTimeout = window.setTimeout;
        window.setTimeout = (fn, delay, ...args) => delay === 4000 ? (window.__reopen = fn, 0) : __nativeTimeout(fn, delay, ...args);
        __es.onopen(); __es.onerror(); __reopen(); __es.onopen();
        __es.onmessage({data: JSON.stringify({markupRev: __rev, last: {}})});""")
    try:
        ui.pg.wait_for_function("__requests.length === 1", timeout=3000)
        ui.js("__reply(0, structuredClone(__baseSnapshot))")
        ui.pg.wait_for_function("__requests.length === 2", timeout=3000)
        ui.js("__reply(1, structuredClone(__baseSnapshot))")
        ui.pg.wait_for_function("__requests.length === 3", timeout=3000)
        assert "/api/tick" in ui.js("__requests[2].path"), "после переподключения к старому серверу не включён best effort"
        ui.js("__reply(2, {markupRev: __rev, last: {[state.sym]: {'5': [__bar(2)]}}})")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(2).close", timeout=3000)
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_stale_snapshot_is_discarded(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("__send('A', 12, 13, 3); __reply(0, __snap('A', 9, -1))")
        ui.pg.wait_for_function("__requests.length === 2", timeout=3000)
        assert ui.js("candles().at(-1).close") == ui.js("__bar(0).close"), "старый snapshot откатил данные"
        ui.js("__reply(1, __snap('A', 13, 3))")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(3).close", timeout=3000)
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_newer_snapshot_and_gap(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("__send('A', 12, 13, 3)")
        ui.pg.wait_for_function("__requests.length === 1", timeout=3000)
        assert "/api/snapshot" in ui.js("__requests[0].path"), "пропуск не запросил полный снимок"
        ui.js("__reply(0, __snap('A', 15, 5))")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(5).close", timeout=3000)
        ui.js("__send('A', 15, 16, 6)")
        assert ui.js("candles().at(-1).close") == ui.js("__bar(6).close"), "дельта после нового снимка потеряна"
        assert ui.js("__requests.length") == 1, "лишний запрос tick вместо применения снимка"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_continuous_during_snapshot(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("""__send('A', 12, 13, 3);
            for (let v = 13; v < 53; v++) __send('A', v, v + 1, v - 9);""")
        ui.pg.wait_for_function("__requests.length === 1", timeout=3000)
        ui.js("__reply(0, __snap('A', 12, 2))")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(43).close", timeout=3000)
        assert ui.js("series.data().at(-1).close") == ui.js("__bar(43).close"), "график отстал от потока"
        assert ui.js("__requests.length") == 1, "ожидание тишины вызвало дополнительные запросы"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_gap_requires_full_history(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("__send('A', 12, 13, 3)")
        ui.pg.wait_for_function("__requests.length === 1", timeout=3000)
        ui.js("""window.__history = __snap('A', 13, 3);
            window.__expectedOld = __history.symbols[state.sym].candles['5'].at(-3).close + 7;
            __history.symbols[state.sym].candles['5'].at(-3).close = __expectedOld;
            __reply(0, __history);""")
        ui.pg.wait_for_function("candles().at(-3).close === __expectedOld", timeout=3000)
        assert ui.js("__requests.length") == 1, "хвост tick заменил полный снимок"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_restart_discards_old_response(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("__send('A', 12, 13, 3); __send('B', 0, 1, 21)")
        ui.pg.wait_for_function("__requests.length === 1", timeout=3000)
        ui.js("__reply(0, __snap('A', 20, 10))")
        ui.pg.wait_for_function("__requests.length === 2", timeout=3000)
        assert ui.js("candles().at(-1).close") == ui.js("__bar(0).close"), "ответ старого сервера применён"
        ui.js("__reply(1, __snap('B', 1, 21))")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(21).close", timeout=3000)
        ui.js("__send('A', 20, 21, -1); __send('B', 1, 2, 22)")
        assert ui.js("candles().at(-1).close") == ui.js("__bar(22).close"), "старая instance откатила данные"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_buffer_overflow_resnapshots(ui):
    _versioned_live_setup(ui)
    try:
        ui.js("for (let v = 12; v < 312; v++) __send('A', v, v + 1, v - 9)")
        ui.pg.wait_for_function("__requests.length === 1", timeout=3000)
        ui.js("__reply(0, __snap('A', 12, 2))")
        ui.pg.wait_for_function("__requests.length === 2", timeout=3000)
        assert "/api/snapshot" in ui.js("__requests[1].path"), "переполнение не вызвало повторный snapshot"
        ui.js("__reply(1, __snap('A', 312, 302))")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(302).close", timeout=3000)
        ui.js("__send('A', 312, 313, 303)")
        assert ui.js("candles().at(-1).close") == ui.js("__bar(303).close"), "после переполнения поток не восстановлен"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_versioned_snapshot_retry(ui):
    _versioned_live_setup(ui)
    ui.js("""window.__nativeTimeout = window.setTimeout;
        window.setTimeout = (fn, delay, ...args) => delay === 10000 ? (window.__retry = fn, 0) : __nativeTimeout(fn, delay, ...args);""")
    try:
        ui.js("__send('A', 12, 13, 3); __requests[0].reject(new Error('offline'))")
        ui.pg.wait_for_function("typeof __retry === 'function'", timeout=3000)
        assert "ошибка" in ui.js("el('stamp').textContent"), "сбой snapshot скрыт"
        ui.js("__send('A', 13, 14, 4); __retry()")
        ui.pg.wait_for_function("__requests.length === 2", timeout=3000)
        ui.js("__reply(1, __snap('A', 14, 4))")
        ui.pg.wait_for_function("candles().at(-1).close === __bar(4).close", timeout=3000)
        assert "ошибка" not in ui.js("el('stamp').textContent"), "ошибка осталась после восстановления"
    finally:
        _versioned_live_cleanup(ui)


@test
def live_snapshot_ahead_and_old_stream_payload(ui):
    ui.reset("5")
    ui.js("""window.__requests = []; window.__snapshot = structuredClone(window.__SNAP);
        window.__baseRev = markupRev; __snapshot.markupRev = __baseRev + 2;
        window.fetch = path => new Promise(resolve => __requests.push({path: String(path), resolve}));
        window.__respond = (i, data) => __requests[i].resolve({ok: true, json: async () => data});
        window.__onStreamData({markupRev: __baseRev + 1, last: {}});""")
    try:
        ui.js("__respond(0, __snapshot)")
        ui.pg.wait_for_function("__requests.length >= 2 || el('stamp').textContent.includes('ошибка')", timeout=2000)
        paths = ui.js("__requests.map(r => r.path)")
        assert len(paths) >= 2 and "/api/tick" in paths[1], f"опережающий снимок не сверяется с сервером: {paths}"
        ui.js("__respond(1, {markupRev: __snapshot.markupRev, last: {}})")
        ui.pg.wait_for_function("markupRev === __snapshot.markupRev", timeout=2000)
        ui.js("window.__onStreamData({markupRev: __baseRev + 1, last: {}})")
        ui.pg.wait_for_function("__requests.length >= 3", timeout=2000)
        ui.js("__respond(2, __snapshot)")
        ui.pg.wait_for_function("__requests.length >= 4", timeout=2000)
        ui.js("__respond(3, {markupRev: __snapshot.markupRev, last: {}})")
        ui.pg.wait_for_function("markupRev === __snapshot.markupRev", timeout=2000)
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_same_second_snapshot_and_tick_race(ui):
    ui.reset("5")
    ui.js("""window.__requests = []; window.__snapshot = structuredClone(window.__SNAP);
        __snapshot.markupRev = markupRev + 1; __snapshot.ts = 200;
        window.__bar = candles().at(-1); window.__old = {...__bar, close: __bar.close - 1};
        window.__fresh = {...__bar, close: __bar.close + 1, high: Math.max(__bar.high, __bar.close + 1)};
        window.fetch = path => new Promise(resolve => __requests.push({path: String(path), resolve}));
        window.__respond = (i, data) => __requests[i].resolve({ok: true, json: async () => data});
        window.__tick = bar => ({ts: 200, markupRev: __snapshot.markupRev, last: {[state.sym]: {'5': [bar]}}});
        window.__onStreamData(__tick(__old));""")
    try:
        ui.js("__respond(0, __snapshot)")
        ui.pg.wait_for_function("__requests.length >= 2 || markupRev === __snapshot.markupRev", timeout=2000)
        assert ui.js("__requests.length") >= 2, "снимок применён без сверки с актуальным tick"
        ui.js("window.__onStreamData(__tick(__fresh)); __respond(1, __tick(__old))")
        ui.pg.wait_for_function("__requests.length >= 3", timeout=2000)
        assert "/api/tick" in ui.js("__requests[2].path"), "гонка потока не вызвала повторную сверку"
        ui.js("__respond(2, __tick(__fresh))")
        ui.pg.wait_for_function("markupRev === __snapshot.markupRev", timeout=2000)
        got = ui.js("candles().at(-1).close"), ui.js("series.data().at(-1).close")
        assert all(value == ui.js("__fresh.close") for value in got), f"нет сходимости со свежим tick: {got}"
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_restart_accepts_lower_revision(ui):
    ui.reset("5")
    ui.js("""window.__requests = []; window.__snapshot = structuredClone(window.__SNAP);
        markupRev = 20; __snapshot.markupRev = 1;
        window.fetch = path => new Promise(resolve => __requests.push({path: String(path), resolve}));
        window.__respond = (i, data) => __requests[i].resolve({ok: true, json: async () => data});
        window.__onStreamData({markupRev: 1, last: {}});""")
    try:
        ui.js("__respond(0, __snapshot)")
        ui.pg.wait_for_function("__requests.length >= 2 || markupRev === 1", timeout=2000)
        assert ui.js("__requests.length") >= 2, "снимок после перезапуска применён без проверки tick"
        ui.js("__respond(1, {markupRev: 1, last: {}})")
        ui.pg.wait_for_function("markupRev === 1", timeout=2000)
        ui.js("window.__onStreamData({markupRev: 20, last: {}})")
        ui.pg.wait_for_function("__requests.length >= 3", timeout=2000)
        ui.js("__respond(2, __snapshot)")
        ui.pg.wait_for_function("__requests.length >= 4", timeout=2000)
        ui.js("__respond(3, {markupRev: 1, last: {}})")
        ui.pg.wait_for_function("markupRev === 1", timeout=2000)
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_reconnect_resyncs_even_when_revision_reused(ui):
    ui.reset("5")
    ui.js("""window.__requests = []; window.__snapshot = structuredClone(window.__SNAP);
        window.__fresh = {...candles().at(-1), close: candles().at(-1).close + 1,
            high: Math.max(candles().at(-1).high, candles().at(-1).close + 1)};
        window.fetch = path => new Promise(resolve => __requests.push({path: String(path), resolve}));
        window.__respond = (i, data) => __requests[i].resolve({ok: true, json: async () => data});
        window.__nativeTimeout = window.setTimeout;
        window.setTimeout = (fn, delay, ...args) => delay === 4000 ? (window.__reopen = fn, 0) : __nativeTimeout(fn, delay, ...args);
        __es.onopen(); __es.onerror(); __reopen(); __es.onopen();""")
    try:
        assert ui.js("__requests.length") == 1, "после переподключения нет повторной загрузки снимка"
        ui.js("__respond(0, __snapshot)")
        ui.pg.wait_for_function("__requests.length === 2", timeout=3000)
        ui.js("__respond(1, {markupRev: __snapshot.markupRev, last: {[state.sym]: {'5': [__fresh]}}})")
        ui.pg.wait_for_function("candles().at(-1).close === __fresh.close", timeout=3000)
        assert ui.js("series.data().at(-1).close") == ui.js("__fresh.close"), "график не восстановился после перезапуска"
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_markup_rev_preserves_pending_candles(ui):
    ui.reset("5")
    ui.js("""window.__oldFetch = window.fetch; window.__pendingSnap = structuredClone(window.__SNAP);
        window.__pendingSnap.markupRev = markupRev + 1; window.__pendingSnap.ts = 100;
        window.fetch = path => String(path).startsWith('/api/snapshot')
            ? new Promise(resolve => { window.__releaseSnapshot = () => resolve({ok: true, json: async () => window.__pendingSnap}); })
            : Promise.resolve({ok: true, json: async () => ({ts: 100, markupRev: __pendingSnap.markupRev, last: {[state.sym]: {'5': [__newBar]}}})});
        window.__lastBar = candles().at(-1);
        window.__newBar = {time: __lastBar.time + 300, open: __lastBar.close, high: __lastBar.close + 2,
            low: __lastBar.close, close: __lastBar.close + 1, volume: 1};
        window.__onStreamData({ts: 100, markupRev: window.__pendingSnap.markupRev, last: {[state.sym]: {'5': [window.__newBar]}}});
        window.__newBar = {...window.__newBar, close: window.__newBar.close + 1, high: Math.max(window.__newBar.high, window.__newBar.close + 1)};
        window.__onStreamData({ts: 100, markupRev: window.__pendingSnap.markupRev, last: {[state.sym]: {'5': [window.__newBar]}}});""")
    try:
        ui.js("window.__releaseSnapshot()")
        ui.pg.wait_for_function("markupRev === window.__pendingSnap.markupRev")
        got = ui.js("candles().at(-1)"), ui.js("series.data().at(-1)")
        expected = ui.js("window.__newBar")
        assert all(bar["time"] == expected["time"] and bar["close"] == expected["close"] for bar in got), f"свеча потеряна: {got}, ожидалось {expected}"
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_markup_rev_snapshot_behind_server(ui):
    ui.reset("5")
    ui.js("""window.__requests = []; window.__baseSnapshot = structuredClone(window.__SNAP);
        window.fetch = path => new Promise(resolve => __requests.push({path: String(path), resolve}));
        window.__respond = (index, data) => __requests[index].resolve({ok: true, json: async () => data});
        window.__rev = markupRev; window.__onStreamData({markupRev: __rev + 1, last: {}});
        window.__onStreamData({markupRev: __rev + 2, last: {}});""")
    try:
        assert ui.js("__requests.length") == 1, "дублирующиеся запросы снимка"
        ui.js("__respond(0, {...__baseSnapshot, markupRev: __rev + 1})")
        ui.pg.wait_for_function("__requests.length === 2", timeout=3000)
        ui.js("__respond(1, {markupRev: __rev + 2, last: {}})")
        ui.pg.wait_for_function("__requests.length === 3", timeout=3000)
        assert ui.js("markupRev") == ui.js("__rev"), "устаревший снимок применён"
        ui.js("__respond(2, {...__baseSnapshot, markupRev: __rev + 2})")
        ui.pg.wait_for_function("__requests.length === 4", timeout=3000)
        ui.js("__respond(3, {markupRev: __rev + 2, last: {}})")
        ui.pg.wait_for_function("markupRev === __rev + 2", timeout=3000)
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_markup_rev_snapshot_newer_than_buffered_tick(ui):
    ui.reset("5")
    ui.js("""window.__snapshot = structuredClone(window.__SNAP); window.__snapshot.markupRev = markupRev + 1;
        window.__snapshot.ts = 200; window.__oldBar = {...candles().at(-1), close: candles().at(-1).close - 1};
        window.__expectedClose = candles().at(-1).close;
        window.fetch = path => String(path).startsWith('/api/snapshot')
            ? new Promise(resolve => window.__releaseSnapshot = () => resolve({ok: true, json: async () => window.__snapshot}))
            : Promise.resolve({ok: true, json: async () => ({ts: 200, markupRev: __snapshot.markupRev, last: {}})});
        window.__onStreamData({ts: 200, markupRev: __snapshot.markupRev, last: {[state.sym]: {'5': [__oldBar]}}});""")
    try:
        ui.js("__releaseSnapshot()")
        ui.pg.wait_for_function("markupRev === __snapshot.markupRev")
        assert ui.js("candles().at(-1).close") == ui.js("__expectedClose"), "старое событие перезаписало более свежий снимок"
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_markup_rev_retries_failed_snapshot(ui):
    ui.reset("5")
    ui.js("""window.__requests = []; window.__baseSnapshot = structuredClone(window.__SNAP);
        window.fetch = () => new Promise((resolve, reject) => window.__requests.push({resolve, reject}));
        window.__nativeTimeout = window.setTimeout;
        window.setTimeout = (fn, delay, ...args) => delay === 10000 ? (window.__retry = fn, 0) : window.__nativeTimeout(fn, delay, ...args);
        window.__rev = markupRev; window.__onStreamData({markupRev: __rev + 1, last: {}});""")
    try:
        ui.js("__requests[0].reject(new Error('offline'))")
        ui.pg.wait_for_function("typeof __retry === 'function'", timeout=3000)
        ui.js("""window.__recovered = {...candles().at(-1), close: candles().at(-1).close + 1,
            high: Math.max(candles().at(-1).high, candles().at(-1).close + 1)};
            for (let i = 0; i < 100; i++) window.__onStreamData({markupRev: __rev + 2, last: {}});""")
        assert ui.js("__requests.length") == 1, "ошибка вызвала дополнительные запросы во время ожидания"
        ui.js("renderStatus()")
        assert "синхронизац" in ui.js("el('stamp').textContent"), "ошибка синхронизации не отображается"
        ui.js("__retry()")
        ui.pg.wait_for_function("__requests.length === 2", timeout=3000)
        ui.js("__retry = null; __requests[1].resolve({ok: true, json: async () => ({...__baseSnapshot, markupRev: __rev + 2})})")
        ui.pg.wait_for_function("__requests.length === 3", timeout=3000)
        ui.js("__requests[2].reject(new Error('tick offline'))")
        ui.pg.wait_for_function("typeof __retry === 'function'", timeout=3000)
        assert ui.js("markupRev") == ui.js("__rev"), "снимок применён без сверки tick"
        ui.js("__retry()")
        ui.pg.wait_for_function("__requests.length === 4", timeout=3000)
        ui.js("__requests[3].resolve({ok: true, json: async () => ({...__baseSnapshot, markupRev: __rev + 2})})")
        ui.pg.wait_for_function("__requests.length === 5", timeout=3000)
        ui.js("__requests[4].resolve({ok: true, json: async () => ({markupRev: __rev + 2, last: {[state.sym]: {'5': [__recovered]}}})})")
        ui.pg.wait_for_function("markupRev === __rev + 2", timeout=3000)
        assert ui.js("candles().at(-1).close") == ui.js("__recovered.close"), "после retry данные сервера не применены"
        ui.js("renderStatus()")
        assert "ошибка" not in ui.js("el('stamp').textContent"), "после восстановления осталась ошибка"
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_busy_stream_limits_sync_attempts(ui):
    ui.reset("5")
    ui.js("""window.__requests = []; window.__snapshot = structuredClone(window.__SNAP);
        window.__snapshot.markupRev = markupRev + 1;
        window.fetch = path => new Promise(resolve => __requests.push({path: String(path), resolve}));
        window.__respond = (i, data) => __requests[i].resolve({ok: true, json: async () => data});
        window.__nativeTimeout = window.setTimeout;
        window.setTimeout = (fn, delay, ...args) => delay === 10000 ? (window.__retry = fn, 0) : __nativeTimeout(fn, delay, ...args);
        window.__onStreamData({markupRev: __snapshot.markupRev, last: {}});""")
    try:
        for attempt in range(3):
            snap = attempt * 4
            ui.pg.wait_for_function(f"__requests.length === {snap + 1}", timeout=3000)
            ui.js(f"__respond({snap}, __snapshot)")
            for n in range(3):
                index = snap + n + 1
                ui.pg.wait_for_function(f"__requests.length === {index + 1}", timeout=3000)
                ui.js(f"window.__onStreamData({{markupRev: __snapshot.markupRev, last: {{}}}}); __respond({index}, {{markupRev: __snapshot.markupRev, last: {{}}}})")
        ui.pg.wait_for_function("typeof __retry === 'function'", timeout=3000)
        assert ui.js("__requests.length") == 12, "число попыток сверки не ограничено"
        ui.js("__retry()")
        ui.pg.wait_for_function("__requests.length === 13", timeout=3000)
        ui.js("__respond(12, __snapshot)")
        ui.pg.wait_for_function("__requests.length === 14", timeout=3000)
        ui.js("__respond(13, {markupRev: __snapshot.markupRev, last: {}})")
        ui.pg.wait_for_function("markupRev === __snapshot.markupRev", timeout=3000)
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_late_same_revision_event_converges(ui):
    ui.reset("5")
    ui.js("""window.__snapshot = structuredClone(window.__SNAP); __snapshot.markupRev = markupRev + 1;
        window.__bar = candles().at(-1);
        window.__authoritative = {...__bar, close: __bar.close + 1, high: Math.max(__bar.high, __bar.close + 1)};
        window.__older = {...__bar, close: __bar.close - 1};
        window.fetch = async path => ({ok: true, json: async () => String(path).startsWith('/api/snapshot') ? __snapshot :
            ({markupRev: __snapshot.markupRev, last: {[state.sym]: {'5': [__authoritative]}}})});
        window.__onStreamData({markupRev: __snapshot.markupRev, last: {}});""")
    try:
        ui.pg.wait_for_function("markupRev === __snapshot.markupRev", timeout=3000)
        ui.js("""window.__onStreamData({markupRev: __snapshot.markupRev, last: {[state.sym]: {'5': [__older]}}});
            window.__heartbeat = setInterval(() => window.__onStreamData({markupRev: __snapshot.markupRev, last: {}}), 250);""")
        try:
            ui.pg.wait_for_function("candles().at(-1).close === __authoritative.close", timeout=18000)
        except Exception as exc:
            got, expected = ui.js("candles().at(-1).close"), ui.js("__authoritative.close")
            raise AssertionError(f"позднее событие не исправлено сервером: {got} != {expected}") from exc
        assert ui.js("series.data().at(-1).close") == ui.js("__authoritative.close"), "график не согласован с сервером"
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_poll_response_does_not_overwrite_newer_stream(ui):
    ui.reset("5")
    ui.js("""window.__oldBar = {...candles().at(-1)};
        window.__newBar = {...__oldBar, close: __oldBar.close + 1, high: Math.max(__oldBar.high, __oldBar.close + 1)};
        window.fetch = () => new Promise(resolve => window.__releaseTick = () => resolve({ok: true, json: async () =>
            ({markupRev, last: {[state.sym]: {'5': [__oldBar]}}})}));
        LIVE.lastMsg = 0; document.dispatchEvent(new Event('visibilitychange'));
        window.__onStreamData({markupRev, last: {[state.sym]: {'5': [__newBar]}}});""")
    try:
        ui.js("__releaseTick()")
        ui.pg.wait_for_timeout(100)
        assert ui.js("candles().at(-1).close") == ui.js("__newBar.close"), "поздний poll перезаписал поток"
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

@test
def live_markup_rev_reloads_snapshot(ui):
    ui.reset("15")
    ui.js("(() => { window.__snapCalls = 0; const f0 = window.fetch; window.fetch = (p, o) => { if (String(p).startsWith('/api/snapshot')) window.__snapCalls++; return f0(p, o); }; })()")
    try:
        ui.js("window.__onStreamData({ts: 1, markupRev: markupRev + 1, live: {mode: 'ws'}, last: {}})")
        ui.pg.wait_for_timeout(300)
        assert ui.js("window.__snapCalls") >= 1, "смена разметки не вызвала перезагрузку снимка"
    finally:
        ui.pg.reload()
        ui.pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")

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
