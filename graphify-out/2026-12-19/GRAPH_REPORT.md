# Graph Report - BTCLevels  (2026-12-19)

## Corpus Check
- 97 files · ~161,097 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 27 file(s) not represented in the graph (top: .npz 21, (none) 3, .pine 2)
- WARNING: 27 of 132 files seen (20%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 1210 nodes · 2360 edges · 82 communities (65 shown, 17 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 160 edges (avg confidence: 0.85)
- Token cost: 178,235 input · 0 output

## Graph Freshness
- Built from commit: `3ef50d49`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- app.js
- draw.js
- test_live.py
- dal_poi.py
- Движок FibDiv
- pivots
- test
- dal_server.py
- Бэклог дашборда
- manual_fib_test.js
- dal_tools.py
- dal_live.py
- Рендер графика
- sys
- pivots_33
- pivots
- numpy
- UI-тест: настройки
- dal_levels.py
- DAL Pine и FibDiv-правила
- FibDiv: роли и матрёшка
- app_indicator_canvas.js
- build_structure
- Урок 3. Виды слома и цели Фибоначчи
- ui_cases_indicators.py
- FibDiv rules (impulse confirmation, 0/1 anchors, targets)
- FibDiv institutional Fibonacci grid
- Сервер: HTTP Handler
- Правила проекта (CLAUDE.md)
- analyze
- app_settings.js
- BTC свинг-анализ 1W→1D
- Зона интереса старшего ТФ (СТФ)
- ui_cases_draw_edit.py
- .series
- POI HTF и v2
- check_poi_htf.py
- ui_cases_positions.py
- Сессии и блоки
- Урок 2: слом структуры
- Zone of interest (POI) 1W/1D
- Урок 2: терминология
- Правила удержания зон
- Предвзятость (Bias)
- install.sh
- Стоп-лосс
- test_blocks_liq.py
- Агент fast-search
- Агент quick-runner
- Крипто: блоки, Форекс: FVG
- build_tools
- MinuteBook
- WSClient
- Правила работы агента в проекте BTCLevels
- Zone holds until body close beyond; wick pierces allowed
- UI
- sys
- check_poi.py
- draw_geometry.js
- install.sh
- copilot-instructions.md
- Conservative vs aggressive stop-loss; trade journal
- LiveFeed
- draw_props.js
- app_live.js
- draw_events.js
- last_tf_bar
- app_indicator_structure.js
- draw_render.js
- draw_toolbar.js
- ui_cases_draw_extra.py
- drawing_tools
- Points of interest (yellow zones, dal_poi.py)
- coder agent (Sonnet)
- fast-search agent (Haiku)
- quick-runner agent (Haiku)
- Crypto favors blocks; Forex favors FVG
- build_tools (dal_tools.py)
- last_tf_bar (dal_live.py)

## God Nodes (most connected - your core abstractions)
1. `test()` - 81 edges
2. `build_tools()` - 22 edges
3. `pivots_33()` - 21 edges
4. `atr()` - 20 edges
5. `build_structure()` - 19 edges
6. `grids_for_tf()` - 19 edges
7. `LiveFeed` - 18 edges
8. `FakeBybit` - 18 edges
9. `pivots()` - 18 edges
10. `draw_drag()` - 17 edges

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

## Communities (82 total, 17 thin omitted)

### Community 0 - "app.js"
Cohesion: 0.11
Nodes (27): Dashboard UX rules (xEnd, label queue, pale fills), applyScale(), buildSeries(), curRange(), DATA(), deepMerge(), drawLines(), fit() (+19 more)

### Community 1 - "draw.js"
Cohesion: 0.11
Nodes (32): addShape(), applyTemplate(), clear(), clearAllWithConfirm(), clearShapes(), cloneShape(), copySelected(), deselect() (+24 more)

### Community 2 - "test_live.py"
Cohesion: 0.17
Nodes (11): FakeBybit, make_feed(), fetch_1m(), test_confirm_rest_heals_hole_after_sleep(), test_fallback_to_alt_domain(), test_rest_down_goes_to_poll_and_back(), test_stale_connection_is_dropped(), test_ws_blocked_rest_dedupe_and_return_to_ws() (+3 more)

### Community 3 - "dal_poi.py"
Cohesion: 0.12
Nodes (14): build_poi(), _dedup(), find_poi_htf(), nearest(), _pack(), _pivot_moves(), htf_series(), saw() (+6 more)

### Community 4 - "Движок FibDiv"
Cohesion: 0.08
Nodes (39): evaluate(), find_impulses(), grid_levels(), grids_for_tf(), add(), parents(), _key(), latest_grid() (+31 more)

### Community 5 - "pivots"
Cohesion: 0.22
Nodes (6): Liquidity: fractals, EQH/EQL, PDH/PDL sweep, build_liquidity(), equal_levels(), fractal_pools(), trend_liquidity(), pivots()

### Community 6 - "test"
Cohesion: 0.10
Nodes (28): all_symbols_and_tfs(), channel_visible_by_default(), dal_lines(), fib_prices_toggle(), legend_eye_trash_catalog(), live_markup_rev_reloads_snapshot(), live_prev_bar_correction(), live_status_modes() (+20 more)

### Community 7 - "dal_server.py"
Cohesion: 0.12
Nodes (15): Live data pipeline (WS, ws-alt, REST, poll fallback), dal_server.py + dashboard/ (snapshot/tick/status endpoints), emit_once(), emitter(), Handler, live_status(), log(), loop() (+7 more)

### Community 8 - "Бэклог дашборда"
Cohesion: 0.07
Nodes (32): Backtest OB-as-POI setup with placebo, Order blocks D/S (OB, Demand/Supply, SCOB, Breaker), Backlog of dashboard improvements, KandlView UX reference, Seven trader methodichki (source), Task 0: KandlView-style dashboard framework, Task 10: RSI with divergence, Task 11: CME Open and Sunday Open (+24 more)

### Community 9 - "manual_fib_test.js"
Cohesion: 0.07
Nodes (21): assert, ctx, fs, labels, lines, path, sandbox, settings (+13 more)

### Community 10 - "dal_tools.py"
Cohesion: 0.09
Nodes (17): Smart Money markup (dal_tools.py), main(), ob_events(), placebo(), resample(), run(), stats(), build_fibdiv() (+9 more)

### Community 11 - "dal_live.py"
Cohesion: 0.19
Nodes (3): check(), main(), run_mode()

### Community 12 - "Рендер графика"
Cohesion: 0.16
Nodes (24): active(), cloneTemplate(), genId(), getKindStore(), getStorage(), list(), mountPicker(), applySelection() (+16 more)

### Community 13 - "sys"
Cohesion: 0.16
Nodes (8): build_client(), build_prompt(), chat_completion(), extract_code(), main(), parse_args(), read_text(), run_script()

### Community 14 - "pivots_33"
Cohesion: 0.11
Nodes (9): Nemotron answer: find_poi_v2, Extreme vertex includes shadow in band, find_poi_v2 generated code, Candle step counting for main-direction 3 steps, POI band merging into zones (greedy by lower bound), pivots_33(), find_poi_v2(), test_rule33_lesson3_counter_candles() (+1 more)

### Community 15 - "pivots"
Cohesion: 0.13
Nodes (7): analyze(), pivots(), zigzag(), pivot_known(), pivots_33(), pivot_known(), pivots_33()

### Community 16 - "numpy"
Cohesion: 0.27
Nodes (5): build_blocks(), _life(), atr(), _bodies(), find_poi()

### Community 17 - "UI-тест: настройки"
Cohesion: 0.12
Nodes (19): DATA (symbols, candles, levels, tools), addBox, addLine, applyScale, bindVerticalPan, buildSeries, DAL levels (VAH/POC/VAL volume profile), drawLevels (+11 more)

### Community 18 - "dal_levels.py"
Cohesion: 0.05
Nodes (34): fetch5m(), fetch_tf(), get(), compute_levels(), fetch_1m(), fetch_daily(), fetch_klines(), fetch_tick_size() (+26 more)

### Community 19 - "DAL Pine и FibDiv-правила"
Cohesion: 0.15
Nodes (14): build_fvgs(), find_fvgs(), _life(), bars(), path(), test_bpr(), test_build_structure_smoke(), test_confirm_then_bos() (+6 more)

### Community 20 - "FibDiv: роли и матрёшка"
Cohesion: 0.11
Nodes (9): RSI, assert, cfg, closes, detect(), latestPivotCandles, latestPivotDivergences, latestPivotValues (+1 more)

### Community 21 - "app_indicator_canvas.js"
Cohesion: 0.13
Nodes (14): boxMid(), candleOpts(), hexA(), paintCandlesTop(), rec(), drawBlock(), fibGrids(), paint() (+6 more)

### Community 22 - "build_structure"
Cohesion: 0.16
Nodes (8): build_structure(), running_extreme(), shift_level(), _weak_alive(), test_inbos_from_lower_tf(), test_inbos_inside_correction(), test_no_inbos_break_without_internal_counter_trend(), test_weak_hidden_after_wick_sweep()

### Community 23 - "Урок 3. Виды слома и цели Фибоначчи"
Cohesion: 0.08
Nodes (30): Горизонтальные уровни на 1W перед зонами на 1D, Манипулятивный вынос над верхней зоной, Переключение предвзятости после BOS, Слом структуры (BOS), Требования к телам свечей (открытие и закрытие выше/ниже), Фейк-слом / снятие ликвидности, Терминология H, L, HH, HL, LL, LH, ДЗ по структуре: маркеры хаев/лоев и линии слома (+22 more)

### Community 24 - "ui_cases_indicators.py"
Cohesion: 0.12
Nodes (21): blocks_count_swept_ended(), blocks_filters(), blocks_not_below(), fib_auto_chip_off_hides_tf(), fib_auto_window(), fib_key_levels(), fib_manual_mode(), fib_roles() (+13 more)

### Community 25 - "FibDiv rules (impulse confirmation, 0/1 anchors, targets)"
Cohesion: 0.14
Nodes (7): DAL_v2.pine TradingView indicator, FibDiv roles main/against/with/fresh, FibDiv rules (impulse confirmation, 0/1 anchors, targets), PoC swing (volume POC of senior impulse), Profile parameters (VA 72%, ~150 bins, UTC, Monday anchor), Test suite (unit, regression baseline, UI), Fixed Range Volume Profile / POC target

### Community 26 - "FibDiv institutional Fibonacci grid"
Cohesion: 0.18
Nodes (12): Exception rule: fast retrace to 0.618, FibDiv institutional Fibonacci grid, Grid completion/cancellation (-0.618 touch, break of 1), RSI divergence only inside Fibo take-profit zone, Target zones by correction depth, Three correction candles rule, Zone -0.18 / -0.27 (profit-taking / reversal), POI zones instead of horizontal levels; Order Flow dominance (+4 more)

### Community 27 - "Сервер: HTTP Handler"
Cohesion: 0.25
Nodes (6): _finish(), _line(), trendlines(), zigzag(), zone_of(), test_support_trendline_break()

### Community 28 - "Правила проекта (CLAUDE.md)"
Cohesion: 0.20
Nodes (9): FVG (Fair Value Gap) imbalance, Three FVG selection rules (session, BOS+hold, 'why'), IFVG (inversion FVG), Approach scenarios: liquidity 'christmas tree' vs 'volume' impulse, Trade 1: short via IFVG after PXV sweep with EMA bouquet, Trade 2: risky short without liquidity shelf, manual exit, PXV level (volume level, pXWv family), BTCUSDT trading day breakdown (levels, POI, MTF entries) (+1 more)

### Community 29 - "analyze"
Cohesion: 0.40
Nodes (4): analyze(), lvl(), struct_ext(), test_break_by_close_after_wick_sweep_of_bos()

### Community 30 - "app_settings.js"
Cohesion: 0.22
Nodes (18): changed(), closeModals(), closeTop(), keyAct(), openManualFibSettings(), openModal(), openPositionSettings(), openSettings() (+10 more)

### Community 31 - "BTC свинг-анализ 1W→1D"
Cohesion: 0.24
Nodes (10): Nemotron answer: pivots_33 v1, pivots_33 generated code (v1), RULE33 constant and pivot_known, Nemotron answer: pivots_33 v2, pivots_33 generated code (v2), RULE33 constant and pivot_known, Nemotron answer: pivots_33 v3, pivots_33 generated code (v3) (+2 more)

### Community 32 - "Зона интереса старшего ТФ (СТФ)"
Cohesion: 0.20
Nodes (7): Урок 1: Технический анализ, вершины, зоны интереса (POI), Support/resistance levels and role reversal, Урок 1 (часть 2): Логика POI, предвзятость, разбор вопросов (OPUSDT, POLUSDT), Зона интереса старшего ТФ (СТФ), Фильтр значимых зон и безопасный ретест, Почему работают зоны 2–3-летней давности (магнит ликвидности), Стили торговли: скальпинг, интрадей, свинг

### Community 33 - "ui_cases_draw_edit.py"
Cohesion: 0.12
Nodes (8): drawing_edit(), drag(), draw(), drawing_more_tools(), drawing_texts_under_candles(), mtf_ema_lines_and_settings(), structure_geometry_after_tf_switch(), structure_options_drawn_or_explained()

### Community 34 - ".series"
Cohesion: 0.33
Nodes (5): cacheKey(), htfBarIndex(), MTFEMA, lastClosedIndex(), tfToMin()

### Community 35 - "POI HTF и v2"
Cohesion: 0.20
Nodes (10): Algorithmic AI levels (strips), Fractal liquidity, Killzone (session overlap), Manipulation windows (Frankfurt, US open 16:30, NY AM/PM, last Asia hour, 14:00), SCOB (Single Candle Order Block), SundayOpen / CME weekly open level, Demand / Supply zones, Scob (single candle order block) (+2 more)

### Community 36 - "check_poi_htf.py"
Cohesion: 0.17
Nodes (7): find_poi_v2(), cut_series(), evaluate(), lesson_hits(), lesson_hits_v2(), load(), test_v2_zone_by_bodies_and_predicted_wick()

### Community 37 - "ui_cases_positions.py"
Cohesion: 0.16
Nodes (22): drawing_behind_legend_control(), drawing_fib_templates(), drawing_manual_fib(), drawing_manual_fib_settings(), drawing_overlapping_selection(), drawing_props_avoid_clicked_fib_level(), drawing_rectangle_hit_bounds(), drawing_selection_after_timeframe_changes() (+14 more)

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
Cohesion: 0.22
Nodes (9): Homework: yellow rectangles with arrows to anchor candle bodies, Higher-timeframe zone priority, matryoshka nesting, High and Low may share one POI corridor; no width limit, No trading when squeezed between opposite zones, Point of Interest (POI) zone, Min vertices: 1 on HTF, 2 on LTF, Урок 2 (часть 1): Структура движения цены, введение, Внешняя и внутренняя структура (матрёшка ТФ) (+1 more)

### Community 43 - "Предвзятость (Bias)"
Cohesion: 0.22
Nodes (9): Предполагаемая зона в точке остановки импульса, Коридор битвы (верхняя вершина и нижний ретест), Предвзятость (Bias), Подтверждение и адаптация зоны по второму касанию, Импульс против накопления, Запрет лонгов в зоне продавца до пробоя, Зеркальная смена роли зоны (4H чаще чем 1D), Одиночная остановка в импульсе на 1D (+1 more)

### Community 44 - "install.sh"
Cohesion: 0.48
Nodes (6): POI HTF 1W/1D zones (find_poi_htf), POI v2 per Urok1 (find_poi_v2, 3+2 pivots, body bounds), Adapt past-cycle POI to current vertices, Extreme POI: body plus wick at edge of movement, Forecast (assumed) POI after impulse end and two scenarios, POI verification: second vertex, three-touch effect

### Community 45 - "Стоп-лосс"
Cohesion: 0.33
Nodes (3): Trend channel replaces liquidity Christmas-tree, channel_lines(), test_channel_lines_rising_support_and_break()

### Community 46 - "test_blocks_liq.py"
Cohesion: 0.25
Nodes (10): find_blocks(), _swept_left(), bars(), test_breaker(), test_demand_multi_candle(), test_fractal_swept_and_eq(), test_ob_with_sweep(), test_ob_without_sweep_flagged() (+2 more)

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

### Community 51 - "MinuteBook"
Cohesion: 0.18
Nodes (3): MinuteBook, RawBook, test_minutebook_trades_and_confirm()

### Community 52 - "WSClient"
Cohesion: 0.21
Nodes (4): WSClient, WSClosed, test_proxy_connect(), proxy()

### Community 53 - "Правила работы агента в проекте BTCLevels"
Cohesion: 0.40
Nodes (4): Генерация крупного кода (`nemotron_cli.py`), Подход к работе и экономия контекста, Правила работы агента в проекте BTCLevels, Правило работы с базой знаний (graphify)

### Community 54 - "Zone holds until body close beyond; wick pierces allowed"
Cohesion: 0.40
Nodes (4): FVG / iFVG / BPR, Zone holds until body close beyond; wick pierces allowed, POI inside impulse; broken zone flips role on retest, LTF entry model: break zone then enter on retest

### Community 57 - "check_poi.py"
Cohesion: 0.24
Nodes (7): find_poi_kde(), find_poi_tight(), find_poi_touch(), main(), match(), run(), trader_zones()

### Community 58 - "draw_geometry.js"
Cohesion: 0.29
Nodes (10): distToSegment(), getHandles(), getShapeCoords(), hitTestShape(), pointInRect(), positionBox(), pToY(), rayEnd() (+2 more)

### Community 63 - "draw_props.js"
Cohesion: 0.33
Nodes (10): applyTemplate(), createPropsPanel(), hideProps(), injectPropsStyles(), mountTemplatePicker(), showProps(), applyColor(), buildPalette() (+2 more)

### Community 64 - "app_live.js"
Cohesion: 0.45
Nodes (9): api(), applySnapshot(), applyTick(), boot(), onStreamData(), openStream(), pull(), renderStatus() (+1 more)

### Community 65 - "draw_events.js"
Cohesion: 0.49
Nodes (9): bindEvents(), cancelDraft(), finishPath(), isControlTarget(), onDblClick(), onKeyDown(), onMouseDown(), onMouseMove() (+1 more)

### Community 66 - "last_tf_bar"
Cohesion: 0.29
Nodes (6): Nemotron answer: add 1m/3m/1W timeframes patch script, patch_file helper (exact single-occurrence replace), TF list (1m,3m,5m,15m,1h,4h,1D,1W), Weekly bar Monday 00:00 UTC alignment, last_tf_bar(), test_last_tf_bar_matches_resample()

### Community 67 - "app_indicator_structure.js"
Cohesion: 0.54
Nodes (7): hline(), paintPdColumn(), paintSess(), paintStructure(), pdLayout(), structOf(), xEnd()

### Community 68 - "draw_render.js"
Cohesion: 0.52
Nodes (6): drawLabel(), drawPosition(), drawShape(), drawTextParts(), positionRR(), setLineDash()

### Community 69 - "draw_toolbar.js"
Cohesion: 0.57
Nodes (6): buildToolbar(), setTool(), styleKind(), updateCursor(), updateToolbar(), updateUndoButton()

### Community 70 - "ui_cases_draw_extra.py"
Cohesion: 0.29
Nodes (4): candles_color_fill_on_top(), drawing_label_and_copy(), rsi_price_divergence(), rsi_settings_persistence_and_live()

## Knowledge Gaps
- **96 isolated node(s):** `Dashboard UX rules (xEnd, label queue, pale fills)`, `Smart Money markup (dal_tools.py)`, `Extreme vertex includes shadow in band`, `Candle step counting for main-direction 3 steps`, `POI band merging into zones (greedy by lower bound)` (+91 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 418 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **17 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `test()` connect `test` to `ui_cases_draw_edit.py`, `ui_cases_positions.py`, `ui_cases_draw_extra.py`, `drawing_tools`, `ui_cases_indicators.py`, `sys`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **What connects `Dashboard UX rules (xEnd, label queue, pale fills)`, `Smart Money markup (dal_tools.py)`, `Extreme vertex includes shadow in band` to the rest of the system?**
  _96 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.11428571428571428 - nodes in this community are weakly interconnected._
- **Why does `Backlog of dashboard improvements` connect `Бэклог дашборда` to `Агент fast-search`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **Should `draw.js` be split into smaller, more focused modules?**
  _Cohesion score 0.10609756097560975 - nodes in this community are weakly interconnected._
- **Should `dal_poi.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1225071225071225 - nodes in this community are weakly interconnected._
- **Should `Движок FibDiv` be split into smaller, more focused modules?**
  _Cohesion score 0.08166969147005444 - nodes in this community are weakly interconnected._