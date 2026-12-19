# Graph Report - BTCLevels  (2026-12-18)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1168 nodes · 2549 edges · 83 communities (54 shown, 29 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 123 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3ef50d49`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Дашборд app.js
- draw.js
- LiveFeed
- dal_poi.py
- Движок FibDiv
- atr
- ui_test.py
- dal_server.py
- Бэклог дашборда
- manual_fib_test.js
- dal_tools.py
- Анализ структуры (контекст)
- Рендер графика
- sys
- pivots_33
- pivots
- numpy
- UI-тест: настройки
- FibDiv: правила методички
- DAL Pine и FibDiv-правила
- FibDiv: роли и матрёшка
- json
- build_structure
- Структура: BOS/Confirm
- FVG и сделки
- FibDiv rules (impulse confirmation, 0/1 anchors, targets)
- FibDiv institutional Fibonacci grid
- Сервер: HTTP Handler
- Правила проекта (CLAUDE.md)
- analyze
- Страница дашборда
- BTC свинг-анализ 1W→1D
- Зона интереса старшего ТФ (СТФ)
- Урок 1: зоны и предвзятость
- .series
- POI HTF и v2
- Структура 3+3
- Встречная Фибо и блоки
- Сессии и блоки
- Урок 2: слом структуры
- Zone of interest (POI) 1W/1D
- Урок 2: терминология
- Правила удержания зон
- Предвзятость (Bias)
- install.sh
- Стоп-лосс
- Агент coder
- Агент fast-search
- Агент quick-runner
- Крипто: блоки, Форекс: FVG
- build_tools
- last_tf_bar
- tools_patch_tf.py
- Правила работы агента в проекте BTCLevels
- Zone holds until body close beyond; wick pierces allowed
- drawing_edit
- main
- drawing_more_tools
- drawing_tools
- install.sh
- copilot-instructions.md
- Conservative vs aggressive stop-loss; trade journal
- candles_color_fill_on_top
- channel_visible_by_default
- drawing_label_and_copy
- drawing_texts_under_candles
- mtf_ema_lines_and_settings
- structure_options_drawn_or_explained
- structure_geometry_after_tf_switch
- ux_fib_labels_on_left
- ux_sess_labels_next_to_peak
- ux_level_labels_avoid_structure_marks
- ux_short_boxes
- ux_eq_shelf_connects_pivots
- ux_last_price_on_scale
- view_survives_reload
- coder agent (Sonnet)
- fast-search agent (Haiku)
- quick-runner agent (Haiku)
- Crypto favors blocks; Forex favors FVG
- build_tools (dal_tools.py)
- last_tf_bar (dal_live.py)

## God Nodes (most connected - your core abstractions)
1. `test()` - 65 edges
2. `paint()` - 22 edges
3. `onMouseDown()` - 22 edges
4. `build_tools()` - 22 edges
5. `pivots_33()` - 21 edges
6. `cfg()` - 20 edges
7. `el()` - 20 edges
8. `atr()` - 20 edges
9. `build_structure()` - 19 edges
10. `grids_for_tf()` - 19 edges

## Surprising Connections (you probably didn't know these)
- `RULE33 constant and pivot_known` --references--> `pivot_known()`  [INFERRED]
  .nemotron/answer_struct33.md → dal_structure.py
- `RULE33 constant and pivot_known` --references--> `pivot_known()`  [INFERRED]
  .nemotron/answer_struct33_v2.md → dal_structure.py
- `RULE33 constant and pivot_known` --references--> `pivot_known()`  [INFERRED]
  .nemotron/answer_struct33_v3.md → dal_structure.py
- `Fixed Range Volume Profile / POC target` --semantically_similar_to--> `DAL levels = Volume Profile (VAH/POC/VAL) on UTC calendar periods`  [INFERRED] [semantically similar]
  methodology/Metodichka_Struktura.md → ALGORITHM.md
- `Matryoshka nesting of FibDiv grids` --semantically_similar_to--> `Higher-timeframe zone priority, matryoshka nesting`  [INFERRED] [semantically similar]
  ALGORITHM.md → methodology/Urok1_POIZones.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Логика работы от POI: bias, цели, запрет лонгов, смена роли** — methodology_urok1_zonyinteresa_bias, methodology_urok1_zonyinteresa_tp_targets, methodology_urok1_zonyinteresa_no_long_in_seller_zone, methodology_urok1_zonyinteresa_role_reversal [EXTRACTED 0.95]
- **Кластер слома структуры (слабая вершина, SMS, BOS, фейк-слом)** — methodology_urok2_struktura_ch1_strong_weak_vertex, methodology_urok2_struktura_ch1_sms, methodology_urok2_struktura_ch1_bos, methodology_urok2_struktura_ch1_fake_break [EXTRACTED 0.95]
- **DAL chart overlay rendering flow** — dal_levels_buildseries, dal_levels_drawlevels, dal_levels_drawoverlay, dal_levels_paintlabels [EXTRACTED 1.00]
- **Five MTF entry models** — methodology_metodichka_vhodmtf_model1_tdp, methodology_metodichka_vhodmtf_model2_liq_in_fvg, methodology_metodichka_vhodmtf_model3_trendline_break, methodology_metodichka_vhodmtf_model4_ai_divergence, methodology_metodichka_vhodmtf_model5_stupenka [EXTRACTED 1.00]
- **Цели патча таймфреймов 1m/3m/1W** — nemotron_ctx_tf_chart_tfs, nemotron_ctx_tf_last_tf_bar, nemotron_ctx_tf_rebuild_candles, nemotron_ctx_tf_build_tools, nemotron_ctx_tf_dashboard_tflist [EXTRACTED 1.00]
- **POI v2 rules from Urok1** — methodology_urok1_poizones_vertex_3plus2, methodology_urok1_poizones_body_not_wick, methodology_urok1_poizones_extreme_poi, methodology_urok1_poizones_vertex_count, algorithm_poi_v2 [EXTRACTED 1.00]
- **Order-block family: OB, Demand/Supply, SCOB (matryoshka)** — methodology_metodichka_sms_order_block, methodology_metodichka_sms_demand_supply, methodology_metodichka_sms_scob [EXTRACTED 1.00]
- **Structure levels BOS/Confirm/SMS/Shift** — methodology_metodichka_struktura_bos, methodology_metodichka_struktura_confirm, methodology_metodichka_struktura_sms, methodology_metodichka_struktura_shift [EXTRACTED 1.00]
- **Trader trade flow (POI, stop/target, entry model, FTA)** — стратегия_trade_algorithm, стратегия_entry_models, стратегия_fta, стратегия_dal_role [EXTRACTED 1.00]
- **FibDiv grid role system** — algorithm_fibdiv_roles, algorithm_fibdiv_matryoshka, algorithm_fibdiv_rules, algorithm_fibdiv_zero_at_end [INFERRED 0.85]
- **Правила Nemotron-кодогенерации в CLAUDE.md** — claude_md_nemotron_codegen_rule, claude_setup_claude_md_nemotron_codegen_rule, zadacha_find_poi_v2_spec [INFERRED 0.85]
- **POI lifecycle: forecast, verify, break, retest** — methodology_urok1_poizones_forecast_zone, methodology_urok1_poizones_verification, methodology_urok1_poizones_breakout_hold, methodology_urok1_poizones_cycle_adaptation [INFERRED 0.85]

## Communities (83 total, 29 thin omitted)

### Community 0 - "Дашборд app.js"
Cohesion: 0.06
Nodes (110): Dashboard UX rules (xEnd, label queue, pale fills), api(), applyScale(), applySnapshot(), applyTick(), BK_NAME, boxEnd(), boxMid() (+102 more)

### Community 1 - "draw.js"
Cohesion: 0.10
Nodes (71): addShape(), applyTemplate(), bindEvents(), buildToolbar(), cancelDraft(), clear(), clearAllWithConfirm(), clearShapes() (+63 more)

### Community 2 - "LiveFeed"
Cohesion: 0.06
Nodes (19): LiveFeed, MinuteBook, WSClient, WSClosed, FakeBybit, make_feed(), fetch_1m(), RawBook (+11 more)

### Community 3 - "dal_poi.py"
Cohesion: 0.06
Nodes (31): Points of interest (yellow zones, dal_poi.py), _bodies(), build_poi(), _dedup(), find_poi(), find_poi_htf(), find_poi_kde(), find_poi_tight() (+23 more)

### Community 4 - "Движок FibDiv"
Cohesion: 0.08
Nodes (39): evaluate(), find_impulses(), grid_levels(), grids_for_tf(), add(), parents(), _key(), latest_grid() (+31 more)

### Community 5 - "atr"
Cohesion: 0.10
Nodes (21): Backtest OB-as-POI setup with placebo, Order blocks D/S (OB, Demand/Supply, SCOB, Breaker), Liquidity: fractals, EQH/EQL, PDH/PDL sweep, Task 4: Blocks D/S, build_blocks(), find_blocks(), _life(), _swept_left() (+13 more)

### Community 6 - "ui_test.py"
Cohesion: 0.10
Nodes (34): all_symbols_and_tfs(), blocks_count_swept_ended(), dal_lines(), drawing_behind_legend_control(), fib_key_levels(), fib_prices_toggle(), fib_roles(), fib_table_toggle() (+26 more)

### Community 7 - "dal_server.py"
Cohesion: 0.14
Nodes (18): fetch_1m(), fetch_daily(), fetch_klines(), fetch_tick_size(), http_json(), load_klines(), main(), resample() (+10 more)

### Community 8 - "Бэклог дашборда"
Cohesion: 0.08
Nodes (29): Backlog of dashboard improvements, KandlView UX reference, Seven trader methodichki (source), Task 0: KandlView-style dashboard framework, Task 10: RSI with divergence, Task 11: CME Open and Sunday Open, Task 1: FibDiv, Task 3: Yellow zones of interest (+21 more)

### Community 9 - "manual_fib_test.js"
Cohesion: 0.07
Nodes (22): assert, ctx, fs, labels, lines, path, sandbox, settings (+14 more)

### Community 10 - "dal_tools.py"
Cohesion: 0.12
Nodes (11): Smart Money markup (dal_tools.py), build_fibdiv(), build_tools(), daily_to_array(), fib_grid(), find_fvg(), find_ob(), legs() (+3 more)

### Community 11 - "Анализ структуры (контекст)"
Cohesion: 0.11
Nodes (11): Nemotron answer: add 1m/3m/1W timeframes patch script, patch_file helper (exact single-occurrence replace), TF list (1m,3m,5m,15m,1h,4h,1D,1W), Weekly bar Monday 00:00 UTC alignment, Live data pipeline (WS, ws-alt, REST, poll fallback), dal_server.py + dashboard/ (snapshot/tick/status endpoints), last_tf_bar(), check() (+3 more)

### Community 12 - "Рендер графика"
Cohesion: 0.16
Nodes (24): active(), cloneTemplate(), genId(), getKindStore(), getStorage(), list(), mountPicker(), applySelection() (+16 more)

### Community 13 - "sys"
Cohesion: 0.17
Nodes (8): build_client(), build_prompt(), chat_completion(), extract_code(), main(), parse_args(), read_text(), run_script()

### Community 14 - "pivots_33"
Cohesion: 0.11
Nodes (9): Nemotron answer: find_poi_v2, Extreme vertex includes shadow in band, find_poi_v2 generated code, Candle step counting for main-direction 3 steps, POI band merging into zones (greedy by lower bound), pivots_33(), find_poi_v2(), test_rule33_lesson3_counter_candles() (+1 more)

### Community 15 - "pivots"
Cohesion: 0.13
Nodes (7): analyze(), pivots(), zigzag(), pivot_known(), pivots_33(), pivot_known(), pivots_33()

### Community 16 - "numpy"
Cohesion: 0.23
Nodes (9): fetch5m(), fetch_tf(), get(), main(), ob_events(), placebo(), resample(), run() (+1 more)

### Community 17 - "UI-тест: настройки"
Cohesion: 0.12
Nodes (19): addBox, addLine, applyScale, bindVerticalPan, buildSeries, DAL levels (VAH/POC/VAL volume profile), DATA (symbols, candles, levels, tools), drawLevels (+11 more)

### Community 18 - "FibDiv: правила методички"
Cohesion: 0.16
Nodes (8): build_html(), compute_levels(), get_lib(), http_bytes(), periods(), volume_profile(), ms(), run()

### Community 19 - "DAL Pine и FibDiv-правила"
Cohesion: 0.21
Nodes (9): build_fvgs(), find_fvgs(), _life(), bars(), test_bpr(), test_fvg_wick_does_not_kill(), test_ifvg_vs_worked_out(), test_shift() (+1 more)

### Community 20 - "FibDiv: роли и матрёшка"
Cohesion: 0.13
Nodes (6): RSI, assert, cfg, closes, detect(), values

### Community 21 - "json"
Cohesion: 0.24
Nodes (8): main(), metrics(), run(), free_port(), main(), read_stream(), scenario(), start()

### Community 22 - "build_structure"
Cohesion: 0.16
Nodes (8): build_structure(), running_extreme(), shift_level(), _weak_alive(), test_inbos_from_lower_tf(), test_inbos_inside_correction(), test_no_inbos_break_without_internal_counter_trend(), test_weak_hidden_after_wick_sweep()

### Community 23 - "Структура: BOS/Confirm"
Cohesion: 0.18
Nodes (14): Противоречие подписи рисунка 34 и определения свипа, Break Fib: цели слома, Слом структуры с закрепом, Контекст оценки слома, Оригинал урока 3: виды слома и Фиба слома, Агрессивный слом с имбалансом, Отмена торговой идеи и стоп-лосс, Слом структуры свипом (+6 more)

### Community 25 - "FibDiv rules (impulse confirmation, 0/1 anchors, targets)"
Cohesion: 0.14
Nodes (7): DAL_v2.pine TradingView indicator, FibDiv roles main/against/with/fresh, FibDiv rules (impulse confirmation, 0/1 anchors, targets), PoC swing (volume POC of senior impulse), Profile parameters (VA 72%, ~150 bins, UTC, Monday anchor), Test suite (unit, regression baseline, UI), Fixed Range Volume Profile / POC target

### Community 26 - "FibDiv institutional Fibonacci grid"
Cohesion: 0.18
Nodes (12): Exception rule: fast retrace to 0.618, FibDiv institutional Fibonacci grid, Grid completion/cancellation (-0.618 touch, break of 1), RSI divergence only inside Fibo take-profit zone, Target zones by correction depth, Three correction candles rule, Zone -0.18 / -0.27 (profit-taking / reversal), POI zones instead of horizontal levels; Order Flow dominance (+4 more)

### Community 27 - "Сервер: HTTP Handler"
Cohesion: 0.23
Nodes (7): _finish(), _line(), trendlines(), zigzag(), zone_of(), test_labels(), test_support_trendline_break()

### Community 28 - "Правила проекта (CLAUDE.md)"
Cohesion: 0.20
Nodes (9): FVG (Fair Value Gap) imbalance, Three FVG selection rules (session, BOS+hold, 'why'), IFVG (inversion FVG), Approach scenarios: liquidity 'christmas tree' vs 'volume' impulse, Trade 1: short via IFVG after PXV sweep with EMA bouquet, Trade 2: risky short without liquidity shelf, manual exit, PXV level (volume level, pXWv family), BTCUSDT trading day breakdown (levels, POI, MTF entries) (+1 more)

### Community 29 - "analyze"
Cohesion: 0.22
Nodes (8): analyze(), lvl(), struct_ext(), path(), test_break_by_close_after_wick_sweep_of_bos(), test_build_structure_smoke(), test_confirm_then_bos(), test_sms_weak_low()

### Community 30 - "Страница дашборда"
Cohesion: 0.18
Nodes (10): blocks_filters(), blocks_not_below(), fib_auto_chip_off_hides_tf(), fib_auto_window(), fib_manual_mode(), fvg_filters(), fvg_not_below_chart(), persistence_after_reload() (+2 more)

### Community 31 - "BTC свинг-анализ 1W→1D"
Cohesion: 0.24
Nodes (10): Nemotron answer: pivots_33 v1, pivots_33 generated code (v1), RULE33 constant and pivot_known, Nemotron answer: pivots_33 v2, pivots_33 generated code (v2), RULE33 constant and pivot_known, Nemotron answer: pivots_33 v3, pivots_33 generated code (v3) (+2 more)

### Community 32 - "Зона интереса старшего ТФ (СТФ)"
Cohesion: 0.20
Nodes (7): Урок 1: Технический анализ, вершины, зоны интереса (POI), Support/resistance levels and role reversal, Урок 1 (часть 2): Логика POI, предвзятость, разбор вопросов (OPUSDT, POLUSDT), Зона интереса старшего ТФ (СТФ), Фильтр значимых зон и безопасный ретест, Почему работают зоны 2–3-летней давности (магнит ликвидности), Стили торговли: скальпинг, интрадей, свинг

### Community 33 - "Урок 1: зоны и предвзятость"
Cohesion: 0.33
Nodes (3): Handler, live_status(), tick_payload()

### Community 34 - ".series"
Cohesion: 0.33
Nodes (5): cacheKey(), htfBarIndex(), MTFEMA, lastClosedIndex(), tfToMin()

### Community 35 - "POI HTF и v2"
Cohesion: 0.20
Nodes (10): Algorithmic AI levels (strips), Fractal liquidity, Killzone (session overlap), Manipulation windows (Frankfurt, US open 16:30, NY AM/PM, last Asia hour, 14:00), SCOB (Single Candle Order Block), SundayOpen / CME weekly open level, Demand / Supply zones, Scob (single candle order block) (+2 more)

### Community 36 - "Структура 3+3"
Cohesion: 0.20
Nodes (10): Переключение предвзятости после BOS, Слом структуры (BOS), Требования к телам свечей (открытие и закрытие выше/ниже), ДЗ по структуре: маркеры хаев/лоев и линии слома, Правило структурной вершины 3+3, Подозрение на слом (SMS), Сильные и слабые вершины, Дискаунт восходящего импульса (+2 more)

### Community 37 - "Встречная Фибо и блоки"
Cohesion: 0.29
Nodes (8): draw_drag(), drawing_fib_templates(), drawing_manual_fib(), drawing_manual_fib_settings(), drawing_overlapping_selection(), drawing_rectangle_hit_bounds(), drawing_selection_after_timeframe_changes(), manual_fib_case()

### Community 38 - "Сессии и блоки"
Cohesion: 0.28
Nodes (6): Правило базы знаний graphify, Nemotron пишет код (nemotron_cli.py), Nemotron пишет код (если есть nemotron_cli.py), Задача: зоны интереса find_poi_v2, Методичка: Урок 1. Зоны интереса, pivots_33(c, n_counter) интерфейс

### Community 39 - "Урок 2: слом структуры"
Cohesion: 0.22
Nodes (9): app.js (скрипт дашборда), DAL Chart live (страница дашборда), Модальное окно индикаторов, lightweight-charts.js, Боковая панель Уровни DAL / FibDiv, Панель таймфреймов #tfs, CHART_TFS / TF_BARS (dal_levels.py), TFLIST / TF_NAME (dashboard/app.js) (+1 more)

### Community 40 - "Zone of interest (POI) 1W/1D"
Cohesion: 0.22
Nodes (8): 100/200 EMA filter on 1D, Market cycles and zone confirmation, Zone of interest (POI) 1W/1D, Range (boxing) and three scenarios, BTCUSDT swing analysis algorithm (1W->1D->4H), POI extreme-and-body rule, FVG validity: body close beyond edge required, Model 5: Stupenka (EMA / AI level break and retest)

### Community 41 - "Урок 2: терминология"
Cohesion: 0.22
Nodes (9): Two trendline types: global HTF and supporting correction, Safe LTF entry via double/triple sweep + RSI divergence + Shift break + FVG, Shift (early LTF structure break), Crooked TDP traded with strong POI confluence, Model 1: TDP (Three Drives Pattern / ending wedge), Model 3: break of supporting trendline in POI, Five MTF entry models, Premium/Discount context (short above 0.5, long below 0.5) (+1 more)

### Community 42 - "Правила удержания зон"
Cohesion: 0.25
Nodes (8): Homework: yellow rectangles with arrows to anchor candle bodies, Higher-timeframe zone priority, matryoshka nesting, High and Low may share one POI corridor; no width limit, No trading when squeezed between opposite zones, Point of Interest (POI) zone, Урок 2 (часть 1): Структура движения цены, введение, Внешняя и внутренняя структура (матрёшка ТФ), Структура движения цены

### Community 43 - "Предвзятость (Bias)"
Cohesion: 0.22
Nodes (9): Предполагаемая зона в точке остановки импульса, Коридор битвы (верхняя вершина и нижний ретест), Предвзятость (Bias), Подтверждение и адаптация зоны по второму касанию, Импульс против накопления, Запрет лонгов в зоне продавца до пробоя, Зеркальная смена роли зоны (4H чаще чем 1D), Одиночная остановка в импульсе на 1D (+1 more)

### Community 44 - "install.sh"
Cohesion: 0.39
Nodes (7): POI HTF 1W/1D zones (find_poi_htf), POI v2 per Urok1 (find_poi_v2, 3+2 pivots, body bounds), Adapt past-cycle POI to current vertices, Extreme POI: body plus wick at edge of movement, Forecast (assumed) POI after impulse end and two scenarios, POI verification: second vertex, three-touch effect, Min vertices: 1 on HTF, 2 on LTF

### Community 45 - "Стоп-лосс"
Cohesion: 0.25
Nodes (4): Trend channel replaces liquidity Christmas-tree, channel_lines(), pivots(), test_channel_lines_rising_support_and_break()

### Community 46 - "Агент coder"
Cohesion: 0.36
Nodes (4): span_label(), cache_tf(), h4_at(), main()

### Community 47 - "Агент fast-search"
Cohesion: 0.29
Nodes (6): Structure: HH/HL/LH/LL, BOS, Confirm, SMS, Shift, Structure 3+3 swing rule (pivots_33), Task 2: Structure + FVG, Buyers/sellers tug-of-war, gates and playing field, Impulses and corrections, Vertex (High/Low) candle set rule 3+2

### Community 48 - "Агент quick-runner"
Cohesion: 0.29
Nodes (7): Counter Fibo (vstrechnaya Fibo) and confluence, Matryoshka effect across timeframes, Fibonacci matryoshka (HTF + counter LTF grid), BPR (Balanced Price Range), Breaker Block, Order Block (OB) two-candle engulfing, Adapted Smart Money philosophy (blocks as variations of one phenomenon)

### Community 49 - "Крипто: блоки, Форекс: FVG"
Cohesion: 0.29
Nodes (6): Base OTE grid (Premium/Discount), Aggressive structure break with FVG (strongest FVG), BOS (Break of Structure), Confirm (structure confirmation level / mirror level), Backtest in TradingView Market Replay, SMS (suspicion of structure shift) and weak low/high

### Community 50 - "build_tools"
Cohesion: 0.29
Nodes (7): Trading sessions (Sydney, Asia, London, New York), Block-in-block entry pattern, Block validity filters (impulse+BOS, no liquidity behind, not mid-range), Market structure HH/HL/LH/LL and 5-candle fractal, BOS ladder across timeframes vs poorly readable structure, Course architecture: sessions, structure, entry models, SMC, Fibonacci, Weekend trading: altcoin selection

### Community 51 - "last_tf_bar"
Cohesion: 0.33
Nodes (6): Горизонтальные уровни на 1W перед зонами на 1D, Манипулятивный вынос над верхней зоной, Фейк-слом / снятие ликвидности, Терминология H, L, HH, HL, LL, LH, Восходящая и нисходящая структуры, Смена направления структуры (резкая и плавная)

### Community 53 - "Правила работы агента в проекте BTCLevels"
Cohesion: 0.40
Nodes (4): Генерация крупного кода (`nemotron_cli.py`), Подход к работе и экономия контекста, Правила работы агента в проекте BTCLevels, Правило работы с базой знаний (graphify)

### Community 54 - "Zone holds until body close beyond; wick pierces allowed"
Cohesion: 0.40
Nodes (4): FVG / iFVG / BPR, Zone holds until body close beyond; wick pierces allowed, POI inside impulse; broken zone flips role on retest, LTF entry model: break zone then enter on retest

### Community 55 - "drawing_edit"
Cohesion: 0.50
Nodes (3): drawing_edit(), drag(), draw()

## Knowledge Gaps
- **95 isolated node(s):** `Smart Money markup (dal_tools.py)`, `patch_file helper (exact single-occurrence replace)`, `Extreme vertex includes shadow in band`, `Candle step counting for main-direction 3 steps`, `POI band merging into zones (greedy by lower bound)` (+90 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 408 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Backlog of dashboard improvements` connect `Бэклог дашборда` to `atr`, `Агент fast-search`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **What connects `Smart Money markup (dal_tools.py)`, `patch_file helper (exact single-occurrence replace)`, `Extreme vertex includes shadow in band` to the rest of the system?**
  _95 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Дашборд app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.05775418275418275 - nodes in this community are weakly interconnected._
- **Why does `find_poi_v2()` connect `dal_poi.py` to `numpy`, `install.sh`, `atr`, `pivots_33`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Should `draw.js` be split into smaller, more focused modules?**
  _Cohesion score 0.0968421052631579 - nodes in this community are weakly interconnected._
- **Why does `POI v2 per Urok1 (find_poi_v2, 3+2 pivots, body bounds)` connect `install.sh` to `Зона интереса старшего ТФ (СТФ)`, `dal_poi.py`, `Агент fast-search`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **Should `LiveFeed` be split into smaller, more focused modules?**
  _Cohesion score 0.05754475703324808 - nodes in this community are weakly interconnected._