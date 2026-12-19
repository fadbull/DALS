from ui_test_support import draw_drag, manual_fib_case, position_case, position_point, position_settings, test


@test
def drawing_long_short_positions(ui):
    """Long/Short: одна фигура position, цель по ходу сделки, стоп 1:1 с другой стороны, R:R,
    правка ручками, перенос, отмена и сохранение после перезагрузки."""
    with position_case(ui):
        pg = ui.pg
        box = pg.locator("#chartWrap").bounding_box()
        x, y = box["x"] + box["width"] * .3, box["y"] + box["height"] * .5
        pg.click("#drawBar button[data-tool=long]")
        draw_drag(pg, x, y, x, y - 70)
        assert ui.js("DRAW.shapes().length") == 0, "вертикальный drag создал позицию без ширины"
        pg.click("#drawBar button[data-tool=long]")
        draw_drag(pg, x, y, x + 120, y)
        assert ui.js("DRAW.shapes().length") == 0, "горизонтальный drag создал позицию без риска"
        pg.click("#drawBar button[data-tool=long]")
        draw_drag(pg, x, y, x + 120, y - 70)
        pg.click("#drawBar button[data-tool=short]")
        draw_drag(pg, x + 200, y, x + 320, y + 70)
        sh = ui.js("DRAW.shapes().map(s => ({kind: s.kind, side: s.side, n: s.pts.length, p: s.pts.map(q => q.p)}))")
        assert [(s["kind"], s["side"], s["n"]) for s in sh] == [("position", "long", 3), ("position", "short", 3)], sh
        (le, lt, ls), (se, st, ss) = sh[0]["p"], sh[1]["p"]
        assert lt > le > ls and st < se < ss, sh
        assert abs((lt - le) - (le - ls)) < 1e-6 * le and abs((se - st) - (ss - se)) < 1e-6 * se, "стоп не 1:1"
        shown = {d["side"]: d for d in ui.drawn("position")}
        assert set(shown) == {"long", "short"} and all(abs(d["rr"] - 1) < 1e-6 for d in shown.values()), shown
        # ручка цели: R:R меняется, отмена возвращает прежнюю геометрию
        ui.js("DRAW.select(DRAW.shapes()[0].id)")
        ui.frame()
        tx, ty = position_point(ui, 0, 1)
        draw_drag(pg, tx, ty, tx, ty - 70)
        rr = {d["side"]: d["rr"] for d in ui.drawn("position")}
        assert rr["long"] > 1.5 and abs(rr["short"] - 1) < 1e-6, rr
        ui.js("DRAW.undo()")
        rr = {d["side"]: d["rr"] for d in ui.drawn("position")}
        assert abs(rr["long"] - 1) < 1e-6, f"отмена не вернула R:R: {rr}"
        # ручка стопа и перенос целиком
        ui.js("DRAW.select(DRAW.shapes()[0].id)")
        ui.frame()
        ui.js("DRAW.select(DRAW.shapes()[0].id)")
        ui.frame()
        sx, sy = position_point(ui, 0, 2)
        draw_drag(pg, sx, sy, sx, sy + 40)
        rr = {d["side"]: d["rr"] for d in ui.drawn("position")}
        assert rr["long"] < .8, f"ручка стопа не сработала: {rr}"
        ex, ey = position_point(ui, 1, 0)
        before = ui.js("DRAW.shapes()[1].pts.map(p => p.p)")
        draw_drag(pg, ex + 40, ey + 20, ex + 40, ey + 60)
        after = ui.js("DRAW.shapes()[1].pts.map(p => p.p)")
        assert all(a < b for a, b in zip(after, before)), (before, after)
        pg.reload()
        pg.wait_for_function("window.DRAWN && DRAWN.position && DRAWN.position.length === 2")
        assert ui.js("DRAW.shapes().map(s => s.side)") == ["long", "short"]

@test
def drawing_position_visibility(ui):
    """Видимость Long и Short независима, переживает перезагрузку; скрытая позиция не рисуется,
    не перехватывает выделение и остаётся сохранённой."""
    with position_case(ui):
        pg = ui.pg
        box = pg.locator("#chartWrap").bounding_box()
        x, y = box["x"] + box["width"] * .3, box["y"] + box["height"] * .5
        pg.click("#drawBar button[data-tool=long]")
        draw_drag(pg, x, y, x + 120, y - 70)
        pg.click("#drawBar button[data-tool=short]")
        draw_drag(pg, x + 200, y, x + 320, y + 70)
        ids = ui.js("DRAW.shapes().map(s => s.id)")
        ui.js("DRAW.select(DRAW.shapes()[0].id)")
        position_settings(ui, False, True)
        assert ui.js("DRAW.selected") is None, "скрытая позиция осталась выделенной"
        assert [d["side"] for d in ui.drawn("position")] == ["short"]
        assert ui.js("DRAW.shapes().length") == 2, "скрытая позиция не сохранена"
        pg.mouse.click(x + 60, y - 35)
        assert ui.js("DRAW.selected") is None, "скрытая позиция перехватила клик"
        pg.mouse.click(x + 260, y + 35)
        assert ui.js("DRAW.selected") == ids[1], "видимая позиция не выделяется"
        pg.reload()
        pg.wait_for_function("window.DRAWN && DRAWN.position && DRAWN.position.length")
        assert [d["side"] for d in ui.drawn("position")] == ["short"]
        pg.click("#drawBar button[data-act=posSettings]")
        assert not pg.locator("#setBody label", has_text="Long").locator("input").is_checked()
        assert pg.locator("#setBody label", has_text="Short").locator("input").is_checked()
        ui.cancel()
        position_settings(ui, True, False)
        assert [d["side"] for d in ui.drawn("position")] == ["long"]
        position_settings(ui, True, True)
        assert sorted(d["side"] for d in ui.drawn("position")) == ["long", "short"]

@test
def drawing_position_label_is_rendered(ui):
    with position_case(ui):
        pg = ui.pg
        box = pg.locator("#chartWrap").bounding_box()
        x, y = box["x"] + box["width"] * .3, box["y"] + box["height"] * .5
        pg.click("#drawBar button[data-tool=long]")
        draw_drag(pg, x, y, x + 120, y - 70)
        pg.locator("#propLabel").fill("MyLongLabel")
        ui.frame()
        labels = ui.js("""(() => {
          const ctx = document.getElementById('ov').getContext('2d');
          const fillText = ctx.fillText;
          const texts = [];
          ctx.fillText = function(text, ...args) {
            texts.push(String(text));
            return fillText.call(this, text, ...args);
          };
          paint();
          ctx.fillText = fillText;
          return texts;
        })()""")
        assert "MyLongLabel" in labels, labels

@test
def drawing_position_fill_shows_actual_default(ui):
    with position_case(ui):
        pg = ui.pg
        box = pg.locator("#chartWrap").bounding_box()
        x, y = box["x"] + box["width"] * .3, box["y"] + box["height"] * .5
        pg.click("#drawBar button[data-tool=long]")
        draw_drag(pg, x, y, x + 120, y - 70)
        assert ui.js("document.querySelector('#propFill').selectedOptions[0].textContent") == "18%"

@test
def drawing_position_handles_preserve_side(ui):
    with position_case(ui):
        pg = ui.pg
        box = pg.locator("#chartWrap").bounding_box()
        x, y = box["x"] + box["width"] * .3, box["y"] + box["height"] * .5
        for side, direction in (("long", -1), ("short", 1)):
            pg.click(f"#drawBar button[data-tool={side}]")
            draw_drag(pg, x, y, x + 120, y + direction * 70)
            entry_x, entry_y = position_point(ui, 0, 0)
            before = ui.js("DRAW.shapes()[0].pts")
            draw_drag(pg, entry_x, entry_y, entry_x, entry_y + direction * 20)
            after = ui.js("DRAW.shapes()[0].pts")
            assert after[0]["p"] != before[0]["p"] and after[1:] == before[1:], (before, after)
            ui.js("DRAW.undo(); DRAW.select(DRAW.shapes()[0].id)")
            ui.frame()
            for offset in (140, -140):
                draw_drag(pg, entry_x, entry_y, entry_x, entry_y + direction * offset)
                pts = ui.js("DRAW.shapes()[0].pts.map(p => p.p)")
                assert (pts[1] > pts[0] > pts[2] if side == "long" else pts[1] < pts[0] < pts[2]), pts
                ui.js("DRAW.undo(); DRAW.select(DRAW.shapes()[0].id)")
                ui.frame()
            target_x, target_y = position_point(ui, 0, 1)
            draw_drag(pg, target_x, target_y, target_x, entry_y - direction * 35)
            pts = ui.js("DRAW.shapes()[0].pts.map(p => p.p)")
            assert (pts[1] >= pts[0] if side == "long" else pts[1] <= pts[0]), pts
            stop_x, stop_y = position_point(ui, 0, 2)
            draw_drag(pg, stop_x, stop_y, stop_x, entry_y + direction * 35)
            pts = ui.js("DRAW.shapes()[0].pts.map(p => p.p)")
            assert (pts[2] <= pts[0] if side == "long" else pts[2] >= pts[0]), pts
            ui.js("DRAW.clear()")

@test
def drawing_position_entry_line_spans_shape(ui):
    with position_case(ui):
        pg = ui.pg
        box = pg.locator("#chartWrap").bounding_box()
        x, y = box["x"] + box["width"] * .3, box["y"] + box["height"] * .5
        pg.click("#drawBar button[data-tool=long]")
        draw_drag(pg, x, y, x + 120, y - 70)
        _, entry_y = position_point(ui, 0, 0)
        shape_color = ui.js("DRAW.shapes()[0].color")
        segments = ui.js("""(() => {
          const ctx = document.getElementById('ov').getContext('2d');
          const original = {beginPath:ctx.beginPath, moveTo:ctx.moveTo, lineTo:ctx.lineTo, stroke:ctx.stroke};
          const segments = [];
          let points = [];
          ctx.beginPath = function() { points = []; return original.beginPath.call(this); };
          ctx.moveTo = function(x, y) { points = [[x, y]]; return original.moveTo.call(this, x, y); };
          ctx.lineTo = function(x, y) { points.push([x, y]); return original.lineTo.call(this, x, y); };
          ctx.stroke = function(...args) {
            if (points.length === 2) segments.push({color:this.strokeStyle, points:points.slice()});
            return original.stroke.apply(this, args);
          };
          paint();
          Object.assign(ctx, original);
          return segments;
        })()""")
        local_y = entry_y - box["y"]
        assert any(s["color"] == shape_color and
                   abs(s["points"][0][1] - local_y) < 1 and
                   abs(s["points"][1][1] - local_y) < 1 and
                   abs(s["points"][1][0] - s["points"][0][0]) > 20 for s in segments), segments

@test
def drawing_props_avoid_horizontal_line(ui):
    pg = ui.pg
    original_viewport = pg.viewport_size
    try:
        pg.set_viewport_size({"width": 420, "height": 310})
        ui.reset("60")
        for hide_rsi in (False, True):
            pg.locator("#rsiPane").evaluate("(el, hidden) => el.hidden = hidden", hide_rsi)
            ui.frame()
            ui.js("DRAW.clear()")
            box = pg.locator("#chartWrap").bounding_box()
            width = ui.js("plotWidth(document.getElementById('chartWrap').clientWidth)")
            height = ui.js("document.getElementById('chartWrap').clientHeight - 26")
            x, y = box["x"] + width * .45, box["y"] + height * .5
            pg.click("#drawBar button[data-tool=hline]")
            pg.mouse.click(x, y)
            ui.frame()
            ui.js("DRAW.select(null)")
            pg.mouse.click(x, y)
            ui.frame()
            covered = pg.evaluate(
                "([x,y]) => !!document.elementFromPoint(x,y)?.closest('#drawProps')", [x, y])
            assert not covered, f"панель перекрыла линию (RSI hidden={hide_rsi})"
            before = ui.js("DRAW.shapes()[0].pts[0].p")
            draw_drag(pg, x, y, x, y + 25)
            after = ui.js("DRAW.shapes()[0].pts[0].p")
            assert after != before, f"перетаскивание линии не сработало (RSI hidden={hide_rsi}): {before} → {after}"
    finally:
        pg.set_viewport_size(original_viewport)

@test
def drawing_fib_template_cancel_restores_selection(ui):
    with manual_fib_case(ui):
        pg = ui.pg
        original_style = ui.js("JSON.stringify(DRAW.style('fib'))")
        ui.js("""(() => {
          DrawTemplates.save('fib', 'RedTpl', {
            style:{color:'#ff0000',w:4,dash:'dash',alpha:0.5,fill:0},
            levels:[{value:0,enabled:true},{value:0.5,enabled:false},{value:1,enabled:true}]
          });
          DrawTemplates.setActive('fib', null);
        })()""")
        pg.click("#drawBar button[data-act=fibSettings]")
        template_id = ui.js("DrawTemplates.list('fib').find(t => t.name === 'RedTpl').id")
        try:
            pg.locator("#fibTemplates [data-tpl=select]").select_option(template_id)
            ui.cancel()
            assert ui.js("DrawTemplates.active('fib')") is None
        finally:
            ui.js(f"DrawTemplates.setActive('fib', null); DrawTemplates.remove('fib', {template_id!r}); DRAW.applyTemplate('fib', {{style:{original_style}}})")

@test
def drawing_fib_template_reset_discards_selection(ui):
    with manual_fib_case(ui):
        pg = ui.pg
        original_style = ui.js("JSON.stringify(DRAW.style('fib'))")
        ui.js("""(() => {
          DrawTemplates.save('fib', 'RedTpl', {
            style:{color:'#ff0000',w:4,dash:'dash',alpha:0.5,fill:0},
            levels:[{value:0,enabled:true},{value:0.5,enabled:false},{value:1,enabled:true}]
          });
          DrawTemplates.setActive('fib', null);
        })()""")
        template_id = ui.js("DrawTemplates.list('fib').find(t => t.name === 'RedTpl').id")
        try:
            pg.click("#drawBar button[data-act=fibSettings]")
            pg.locator("#fibTemplates [data-tpl=select]").select_option(template_id)
            pg.click("#setReset")
            ui.ok()
            assert ui.js("JSON.stringify(DRAW.style('fib'))") == original_style
            assert ui.js("DrawTemplates.active('fib')") is None
        finally:
            ui.js(f"DrawTemplates.setActive('fib', null); DrawTemplates.remove('fib', {template_id!r}); DRAW.applyTemplate('fib', {{style:{original_style}}})")
