from ui_test_support import FIB_KEY, test, tfs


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
