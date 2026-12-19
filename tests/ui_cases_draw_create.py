import re

from ui_test_support import draw_drag, manual_fib_case, test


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
def drawing_props_avoid_clicked_fib_level(ui):
    with manual_fib_case(ui):
        pg = ui.pg
        box = pg.locator("#chartWrap").bounding_box()
        width = ui.js("plotWidth(document.getElementById('chartWrap').clientWidth)")
        height = ui.js("document.getElementById('chartWrap').clientHeight - 26")
        x0, x1 = box["x"] + width * .6, box["x"] + width * .88
        level0_y, level1_y = box["y"] + height - 20, box["y"] + 20

        pg.click("#drawBar button[data-tool=fib]")
        draw_drag(pg, x0, level1_y, x1, level0_y)
        pg.mouse.click(box["x"] + width * .2, box["y"] + height * .5)
        assert ui.js("DRAW.selected") is None

        click_x = x0 + (x1 - x0) * .75
        pg.mouse.click(click_x, level0_y)
        ui.frame()
        assert ui.js("DRAW.selected === DRAW.shapes()[0].id")

        panel = pg.locator("#drawProps").bounding_box()
        assert not (panel["x"] <= click_x <= panel["x"] + panel["width"] and
                    panel["y"] <= level0_y <= panel["y"] + panel["height"]), \
            f"панель перекрыла выбранный уровень: {panel}"
        assert box["x"] <= panel["x"] and panel["x"] + panel["width"] <= box["x"] + width, panel
        assert box["y"] <= panel["y"] and panel["y"] + panel["height"] <= box["y"] + height, panel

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
        assert len(levels) == 2 and .5 not in levels[0] and .5 in levels[1], levels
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
