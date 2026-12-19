from ui_test_support import test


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
