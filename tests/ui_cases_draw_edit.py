from ui_test_support import test


@test
def drawing_rectangle_offscreen_vertical_resize(ui):
    ui.reset("60")
    ui.js("DRAW.clear()")
    pg = ui.pg
    box = pg.locator("#chartWrap").bounding_box()
    width = ui.js("plotWidth(document.getElementById('chartWrap').clientWidth)")
    x, y = box["x"] + width * .25, box["y"] + box["height"] * .35

    def drag(x1, y1, dx, dy):
        pg.mouse.move(x1, y1)
        pg.mouse.down()
        pg.mouse.move(x1 + dx, y1 + dy, steps=8)
        pg.mouse.up()

    def points():
        return ui.js("DRAW.shapes()[0].pts")

    def prices():
        return sorted(p["p"] for p in points())

    def edge_y(top):
        ys = ui.js("DRAW.shapes()[0].pts.map(p => series.priceToCoordinate(p.p))")
        return box["y"] + (min(ys) if top else max(ys))

    for reverse in (False, True):
        ui.js("DRAW.clear()")
        pg.click("#drawBar button[data-tool=rect]")
        drag(x, y, 120, 100)
        pg.evaluate("""(reverse) => {
            const pts = DRAW.shapes()[0].pts;
            const span = pts[1].t - pts[0].t;
            pts[0].t -= span * 30;
            pts[1].t += span * 30;
            if (reverse) pts.reverse();
            requestPaint();
        }""", reverse)
        ui.frame()
        original = points()
        before_prices = prices()
        times = sorted(p["t"] for p in original)
        logical = ui.js("""() => {
            const c = candles(), step = c[1].time - c[0].time;
            return DRAW.shapes()[0].pts.map(p => (p.t - c[0].time) / step).sort((a,b) => a-b);
        }""")
        visible = ui.js("chart.timeScale().getVisibleLogicalRange()")
        assert logical[0] < visible["from"] and logical[1] > visible["to"], (logical, visible)

        cx = box["x"] + width / 2
        pg.mouse.move(cx, edge_y(True))
        assert pg.locator("#chartWrap").evaluate("(el) => getComputedStyle(el).cursor") == "ns-resize"
        drag(cx, edge_y(True), 15, -30)
        top_prices = prices()
        assert sorted(p["t"] for p in points()) == times, "верхняя ручка изменила время или перенесла фигуру"
        assert top_prices[0] == before_prices[0] and top_prices[1] > before_prices[1], (before_prices, top_prices)

        drag(cx, edge_y(False), -15, 30)
        bottom_prices = prices()
        assert sorted(p["t"] for p in points()) == times, "нижняя ручка изменила время"
        assert bottom_prices[0] < top_prices[0] and bottom_prices[1] == top_prices[1], (top_prices, bottom_prices)
        pg.click("#drawBar button[data-act=undo]")
        assert prices() == top_prices, "отмена не восстановила нижнюю границу"

        top_y, bottom_y = edge_y(True), edge_y(False)
        pg.mouse.click(cx + 100, (top_y + bottom_y) / 2)
        drag(cx, top_y, 0, bottom_y - top_y + 20)
        crossed = prices()
        assert sorted(p["t"] for p in points()) == times
        assert crossed[1] == top_prices[0] and crossed[0] < top_prices[0], (top_prices, crossed)
        pg.click("#drawBar button[data-act=undo]")
        assert prices() == top_prices, "отмена не восстановила пересечённые границы"

        middle_y = (edge_y(True) + edge_y(False)) / 2
        drag(cx + 100, middle_y, 25, 20)
        moved = points()
        assert sorted(p["t"] for p in moved) != times and prices() != top_prices, "перенос за тело не работает"
    ui.js("DRAW.clear()")


@test
def drawing_rectangle_partial_visible_resize_persists(ui):
    ui.reset("60")
    ui.js("DRAW.clear()")
    pg = ui.pg
    box = pg.locator("#chartWrap").bounding_box()
    width = ui.js("plotWidth(document.getElementById('chartWrap').clientWidth)")
    x, y = box["x"] + width * .25, box["y"] + box["height"] * .35
    pg.click("#drawBar button[data-tool=rect]")
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 120, y + 100, steps=8); pg.mouse.up()
    ui.js("""() => {
        const pts = DRAW.shapes()[0].pts;
        pts[1].t += (pts[1].t - pts[0].t) * 30;
        requestPaint();
    }""")
    ui.frame()
    before = ui.js("DRAW.shapes()[0].pts")
    handle_x = (x + box["x"] + width) / 2
    pg.mouse.move(handle_x, y); pg.mouse.down()
    pg.mouse.move(handle_x, y - 25, steps=8); pg.mouse.up()
    after = ui.js("DRAW.shapes()[0].pts")
    assert [p["t"] for p in after] == [p["t"] for p in before]
    assert after[0]["p"] > before[0]["p"] and after[1]["p"] == before[1]["p"], (before, after)
    pg.reload()
    pg.wait_for_function("window.DRAW && DRAW.shapes().length === 1")
    assert ui.js("DRAW.shapes()[0].pts") == after, "размер не сохранился после перезагрузки"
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
