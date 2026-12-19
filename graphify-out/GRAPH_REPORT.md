# Graph Report - BTCLevels  (2026-12-19)

## Corpus Check
- 107 files · ~169,882 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 27 file(s) not represented in the graph (top: .npz 21, (none) 3, .pine 2)
- WARNING: 27 of 134 files seen (20%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.
- WARNING: 10 Office documents could not be converted; their extracted text was not refreshed.
- Graph integrity: 12 self-loops (also present before this update); no missing endpoints.

## Summary
- 1466 nodes · 2887 edges · 115 communities (89 shown, 26 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 203 edges (avg confidence: 0.85)
- Token cost: unavailable; agent usage was not reported.

## Community Hubs (Navigation)
- dal_poi.py
- test
- dal_tools.py
- draw.js
- app.js
- dal_levels.py
- ui_cases_positions.py
- test_live.py
- manual_fib_test.js
- Рендер графика
- app_indicator_canvas.js
- ui_cases_indicators.py
- dal_server.py
- PublicationTests
- _versioned_live_cleanup
- emit_once
- MarkupScheduler
- app_live.js
- FibDiv: роли и матрёшка
- pivots
- UI-тест: настройки
- dal_structure.py
- app_settings.js
- sys
- Движок FibDiv
- analyze
- test_live.py
- ui_cases_draw_edit.py
- Бэклог дашборда
- sys
- test_dal_levels_html.py
- test_blocks_liq.py
- json
- pivots
- Бэклог дашборда
- Движок FibDiv
- LiveFeed
- WSClient
- pivots_33
- Урок 3. Виды слома и цели Фибоначчи
- Движок FibDiv
- UI
- dal_structure.py
- draw_geometry.js
- FibDiv institutional Fibonacci grid
- test_server_scheduler.py
- test_live_net.py
- Handler
- draw_props.js
- Правила проекта (CLAUDE.md)
- BTC свинг-анализ 1W→1D
- Community 51
- check_poi.py
- Зона интереса старшего ТФ (СТФ)
- Движок FibDiv
- Zone holds until body close beyond; wick pierces allowed
- draw_events.js
- .series
- POI HTF и v2
- OTE сетка на структурном импульсе
- DAL levels = Volume Profile (VAH/POC/VAL) on UTC calendar periods
- app_bootstrap.js
- DAL Pine и FibDiv-правила
- Урок 2: слом структуры
- Zone of interest (POI) 1W/1D
- Урок 2: терминология
- Правила удержания зон
- Предвзятость (Bias)
- last_tf_bar
- Движок FibDiv
- install.sh
- snapshot_at.py
- app_indicator_structure.js
- Community 75
- test_live.py
- os
- draw_render.js
- draw_toolbar.js
- Агент quick-runner
- Крипто: блоки, Форекс: FVG
- build_tools
- Агент fast-search
- .test_callback_is_installed_before_feed_threads_start
- Community 86
- Стоп-лосс
- datetime
- Community 90
- Правила работы агента в проекте BTCLevels
- Community 92
- Сессии и блоки
- Community 94
- Community 95
- Community 96
- analyze
- dal_structure.py
- .test_weekly_history_correction_and_concurrent_changes
- Community 100
- install.sh
- copilot-instructions.md
- Conservative vs aggressive stop-loss; trade journal
- coder agent (Sonnet)
- fast-search agent (Haiku)
- quick-runner agent (Haiku)
- Crypto favors blocks; Forex favors FVG
- build_tools (dal_tools.py)
- last_tf_bar (dal_live.py)

## God Nodes (most connected - your core abstractions)
1. `test()` - 114 edges
2. `MinuteBook` - 39 edges
3. `PublicationTests` - 38 edges
4. `refresh_markup()` - 23 edges
5. `build_structure()` - 22 edges
6. `pivots_33()` - 21 edges
7. `build_tools()` - 21 edges
8. `_versioned_live_setup()` - 21 edges
9. `_versioned_live_cleanup()` - 21 edges
10. `LiveFeed` - 19 edges

## Surprising Connections (you probably didn't know these)
- `Fixed Range Volume Profile / POC target` --semantically_similar_to--> `DAL levels = Volume Profile (VAH/POC/VAL) on UTC calendar periods`  [INFERRED] [semantically similar]
  methodology/Metodichka_Struktura.md → ALGORITHM.md
- `RULE33 constant and pivot_known` --references--> `pivot_known()`  [INFERRED]
  .nemotron/answer_struct33.md → dal_structure.py
- `RULE33 constant and pivot_known` --references--> `pivot_known()`  [INFERRED]
  .nemotron/answer_struct33_v2.md → dal_structure.py
- `RULE33 constant and pivot_known` --references--> `pivot_known()`  [INFERRED]
  .nemotron/answer_struct33_v3.md → dal_structure.py
- `Structure 3+3 swing rule (pivots_33)` --semantically_similar_to--> `Vertex (High/Low) candle set rule 3+2`  [INFERRED] [semantically similar]
  ALGORITHM.md → methodology/Urok1_POIZones.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Логика работы от POI: bias, цели, запрет лонгов, смена роли** — methodology_urok1_zonyinteresa_bias, methodology_urok1_zonyinteresa_tp_targets, methodology_urok1_zonyinteresa_no_long_in_seller_zone, methodology_urok1_zonyinteresa_role_reversal [EXTRACTED 0.95]
- **Кластер слома структуры (слабая вершина, SMS, BOS, фейк-слом)** — methodology_urok2_struktura_ch1_strong_weak_vertex, methodology_urok2_struktura_ch1_sms, methodology_urok2_struktura_ch1_bos, methodology_urok2_struktura_ch1_fake_break [EXTRACTED 0.95]
- **DAL chart overlay rendering flow** — dal_levels_buildseries, dal_levels_drawlevels, dal_levels_drawoverlay, dal_levels_paintlabels [EXTRACTED 1.00]
- **Five MTF entry models** — methodology_metodichka_vhodmtf_model1_tdp, methodology_metodichka_vhodmtf_model2_liq_in_fvg, methodology_metodichka_vhodmtf_model3_trendline_break, methodology_metodichka_vhodmtf_model4_ai_divergence, methodology_metodichka_vhodmtf_model5_stupenka [EXTRACTED 1.00]
- **Цели патча таймфреймов 1m/3m/1W** — nemotron_ctx_tf_chart_tfs, nemotron_ctx_tf_last_tf_bar, nemotron_ctx_tf_rebuild_candles, nemotron_ctx_tf_build_tools, nemotron_ctx_tf_dashboard_tflist [EXTRACTED 1.00]
- **Order-block family: OB, Demand/Supply, SCOB (matryoshka)** — methodology_metodichka_sms_order_block, methodology_metodichka_sms_demand_supply, methodology_metodichka_sms_scob [EXTRACTED 1.00]
- **Structure levels BOS/Confirm/SMS/Shift** — methodology_metodichka_struktura_bos, methodology_metodichka_struktura_confirm, methodology_metodichka_struktura_sms, methodology_metodichka_struktura_shift [EXTRACTED 1.00]
- **Trader trade flow (POI, stop/target, entry model, FTA)** — стратегия_trade_algorithm, стратегия_entry_models, стратегия_fta, стратегия_dal_role [EXTRACTED 1.00]
- **POI lifecycle: forecast, verify, break, retest** — methodology_urok1_poizones_forecast_zone, methodology_urok1_poizones_verification, methodology_urok1_poizones_breakout_hold, methodology_urok1_poizones_cycle_adaptation [INFERRED 0.85]
- **POI v2 rules from Urok1** — methodology_urok1_poizones_vertex_3plus2, methodology_urok1_poizones_body_not_wick, methodology_urok1_poizones_extreme_poi, methodology_urok1_poizones_vertex_count, algorithm_poi_v2 [EXTRACTED 1.00]
- **FibDiv grid role system** — algorithm_fibdiv_roles, algorithm_fibdiv_matryoshka, algorithm_fibdiv_rules, algorithm_fibdiv_zero_at_end [INFERRED 0.85]

## Communities (115 total, 26 thin omitted)

### Community 0 - "dal_poi.py"
Cohesion: 0.06
Nodes (35): Nemotron answer: find_poi_v2, Extreme vertex includes shadow in band, find_poi_v2 generated code, Candle step counting for main-direction 3 steps, POI band merging into zones (greedy by lower bound), _bodies(), build_poi(), _dedup() (+27 more)

### Community 1 - "test"
Cohesion: 0.07
Nodes (41): all_symbols_and_tfs(), channel_visible_by_default(), dal_lines(), fib_prices_toggle(), legend_eye_trash_catalog(), live_busy_stream_limits_sync_attempts(), live_late_same_revision_event_converges(), live_markup_freshness_legacy_server() (+33 more)

### Community 2 - "dal_tools.py"
Cohesion: 0.08
Nodes (18): Smart Money markup (dal_tools.py), main(), ob_events(), placebo(), resample(), run(), stats(), build_fibdiv() (+10 more)

### Community 3 - "draw.js"
Cohesion: 0.11
Nodes (32): addShape(), applyTemplate(), clear(), clearAllWithConfirm(), clearShapes(), cloneShape(), copySelected(), deselect() (+24 more)

### Community 4 - "app.js"
Cohesion: 0.11
Nodes (27): Dashboard UX rules (xEnd, label queue, pale fills), applyScale(), buildSeries(), curRange(), DATA(), deepMerge(), drawLines(), fit() (+19 more)

### Community 5 - "dal_levels.py"
Cohesion: 0.15
Nodes (15): compute_levels(), fetch_1m(), fetch_daily(), fetch_klines(), fetch_tick_size(), http_bytes(), http_json(), _kline_rows() (+7 more)

### Community 6 - "ui_cases_positions.py"
Cohesion: 0.13
Nodes (23): drawing_behind_legend_control(), drawing_fib_templates(), drawing_manual_fib(), drawing_manual_fib_settings(), drawing_overlapping_selection(), drawing_props_avoid_clicked_fib_level(), drawing_rectangle_hit_bounds(), drawing_selection_after_timeframe_changes() (+15 more)

### Community 7 - "test_live.py"
Cohesion: 0.12
Nodes (14): Live data pipeline (WS, ws-alt, REST, poll fallback), dal_server.py + dashboard/ (snapshot/tick/status endpoints), candle(), test_closed_update_callback_outside_lock(), test_closed_update_concurrent_duplicates(), confirm(), test_closed_update_correction_and_gap(), test_closed_update_empty_book_and_removed_history() (+6 more)

### Community 8 - "manual_fib_test.js"
Cohesion: 0.07
Nodes (21): assert, ctx, fs, labels, lines, path, sandbox, settings (+13 more)

### Community 9 - "Рендер графика"
Cohesion: 0.16
Nodes (24): active(), cloneTemplate(), genId(), getKindStore(), getStorage(), list(), mountPicker(), applySelection() (+16 more)

### Community 10 - "app_indicator_canvas.js"
Cohesion: 0.13
Nodes (14): boxMid(), candleOpts(), hexA(), paintCandlesTop(), rec(), drawBlock(), fibGrids(), paint() (+6 more)

### Community 11 - "ui_cases_indicators.py"
Cohesion: 0.12
Nodes (21): blocks_count_swept_ended(), blocks_filters(), blocks_not_below(), fib_auto_chip_off_hides_tf(), fib_auto_window(), fib_key_levels(), fib_manual_mode(), fib_roles() (+13 more)

### Community 12 - "dal_server.py"
Cohesion: 0.14
Nodes (13): Markup recalculation scheduler, markupStatus, emitter(), fallback_candles(), log(), loop(), main(), publish_state() (+5 more)

### Community 13 - "PublicationTests"
Cohesion: 0.18
Nodes (3): refresh_markup(), tick_payload(), PublicationTests

### Community 14 - "_versioned_live_cleanup"
Cohesion: 0.17
Nodes (22): live_versioned_buffer_overflow_resnapshots(), live_versioned_continuous_during_snapshot(), live_versioned_current_poll_failure_is_visible(), live_versioned_full_tick_needs_snapshot(), live_versioned_gap_requires_full_history(), live_versioned_late_poll_failure_preserves_stream_status(), live_versioned_late_poll_preserves_stream_status(), live_versioned_newer_snapshot_and_gap() (+14 more)

### Community 15 - "emit_once"
Cohesion: 0.17
Nodes (6): MinuteBook, _correction_outside_tail(), emit_once(), bars(), resample(), write()

### Community 16 - "MarkupScheduler"
Cohesion: 0.20
Nodes (4): MarkupScheduler, work(), calculate(), SchedulerTests

### Community 17 - "app_live.js"
Cohesion: 0.35
Nodes (18): api(), applySnapshot(), applyTick(), boot(), bufferVersioned(), observeStatus(), onStreamData(), openStream() (+10 more)

### Community 18 - "FibDiv: роли и матрёшка"
Cohesion: 0.11
Nodes (9): RSI, assert, cfg, closes, detect(), latestPivotCandles, latestPivotDivergences, latestPivotValues (+1 more)

### Community 19 - "pivots"
Cohesion: 0.13
Nodes (7): analyze(), pivots(), zigzag(), pivot_known(), pivots_33(), pivot_known(), pivots_33()

### Community 20 - "UI-тест: настройки"
Cohesion: 0.12
Nodes (19): DATA (symbols, candles, levels, tools), addBox, addLine, applyScale, bindVerticalPan, buildSeries, DAL levels (VAH/POC/VAL volume profile), drawLevels (+11 more)

### Community 21 - "dal_structure.py"
Cohesion: 0.15
Nodes (10): build_structure(), running_extreme(), shift_level(), trendlines(), zigzag(), _zigzag_with_pivots(), test_inbos_from_lower_tf(), test_inbos_inside_correction() (+2 more)

### Community 22 - "app_settings.js"
Cohesion: 0.22
Nodes (18): changed(), closeModals(), closeTop(), keyAct(), openManualFibSettings(), openModal(), openPositionSettings(), openSettings() (+10 more)

### Community 23 - "sys"
Cohesion: 0.16
Nodes (8): build_client(), build_prompt(), chat_completion(), extract_code(), main(), parse_args(), read_text(), run_script()

### Community 24 - "Движок FibDiv"
Cohesion: 0.18
Nodes (11): evaluate(), grid_levels(), grids_for_tf(), add(), parents(), _key(), latest_grid(), _local_extrema() (+3 more)

### Community 25 - "analyze"
Cohesion: 0.20
Nodes (13): analyze(), bars(), path(), test_bpr(), test_break_by_close_after_wick_sweep_of_bos(), test_build_structure_smoke(), test_confirm_then_bos(), test_fvg_wick_does_not_kill() (+5 more)

### Community 26 - "test_live.py"
Cohesion: 0.27
Nodes (7): FakeBybit, test_fallback_to_alt_domain(), test_stale_connection_is_dropped(), test_ws_blocked_rest_dedupe_and_return_to_ws(), test_ws_reconnect_after_drop(), test_ws_subscribe_trades_kline_and_ping(), wait()

### Community 27 - "ui_cases_draw_edit.py"
Cohesion: 0.12
Nodes (8): drawing_edit(), drag(), draw(), drawing_more_tools(), drawing_texts_under_candles(), mtf_ema_lines_and_settings(), structure_geometry_after_tf_switch(), structure_options_drawn_or_explained()

### Community 28 - "Бэклог дашборда"
Cohesion: 0.12
Nodes (16): Backtest OB-as-POI setup with placebo, Order blocks D/S (OB, Demand/Supply, SCOB, Breaker), Backlog of dashboard improvements, KandlView UX reference, Seven trader methodichki (source), Task 0: KandlView-style dashboard framework, Task 10: RSI with divergence, Task 11: CME Open and Sunday Open (+8 more)

### Community 29 - "sys"
Cohesion: 0.18
Nodes (6): candles_color_fill_on_top(), drawing_label_and_copy(), rsi_price_divergence(), rsi_settings_persistence_and_live(), main(), build_page()

### Community 30 - "test_dal_levels_html.py"
Cohesion: 0.12
Nodes (3): main(), patch_file(), DalLevelsHtmlTests

### Community 31 - "test_blocks_liq.py"
Cohesion: 0.21
Nodes (11): find_blocks(), _life(), _swept_left(), bars(), test_breaker(), test_demand_multi_candle(), test_fractal_swept_and_eq(), test_ob_with_sweep() (+3 more)

### Community 32 - "json"
Cohesion: 0.26
Nodes (8): main(), metrics(), run(), free_port(), main(), read_stream(), scenario(), start()

### Community 33 - "pivots"
Cohesion: 0.19
Nodes (7): Liquidity: fractals, EQH/EQL, PDH/PDL sweep, build_blocks(), atr(), build_liquidity(), equal_levels(), fractal_pools(), trend_liquidity()

### Community 34 - "Бэклог дашборда"
Cohesion: 0.14
Nodes (16): Backtest of formalized setup (~+0.11 R after costs), Confirmed vs hypothesis table, Role of DAL levels: obstacle map, Numbered entry models (#1 stairs, #2 SMT and break), Fibonacci grid (0 ... 1, OTE, targets -0.18/-0.27/-0.618), Fib Div nesting (large vs small grid), FTA (First Trouble Area), Trader indicators (KZP, ICT HTF Candles, RSI div, VPVR, DAL, EMA, FVG/iFVG) (+8 more)

### Community 35 - "Движок FibDiv"
Cohesion: 0.23
Nodes (8): find_impulses(), _simulate(), resample_ohlc(), fmt_t(), load(), main(), ts(), base()

### Community 37 - "WSClient"
Cohesion: 0.21
Nodes (4): WSClient, WSClosed, test_proxy_connect(), proxy()

### Community 38 - "pivots_33"
Cohesion: 0.14
Nodes (4): pivots_33(), find_poi_v2(), test_rule33_lesson3_counter_candles(), test_rule33_needs_three_progressive_candles()

### Community 39 - "Урок 3. Виды слома и цели Фибоначчи"
Cohesion: 0.18
Nodes (14): Противоречие подписи рисунка 34 и определения свипа, Break Fib: цели слома, Слом структуры с закрепом, Контекст оценки слома, Оригинал урока 3: виды слома и Фиба слома, Агрессивный слом с имбалансом, Отмена торговой идеи и стоп-лосс, Слом структуры свипом (+6 more)

### Community 40 - "Движок FibDiv"
Cohesion: 0.33
Nodes (12): bars(), run(), test_body_close_above_moves_zero(), test_break_of_one_cancels(), test_down_mirror(), test_lifecycle_targets(), test_quick_618_exception(), test_second_red_must_be_deeper() (+4 more)

### Community 42 - "dal_structure.py"
Cohesion: 0.18
Nodes (7): Structure: HH/HL/LH/LL, BOS, Confirm, SMS, Shift, Structure 3+3 swing rule (pivots_33), Task 2: Structure + FVG, _finish(), _line(), pivots(), zone_of()

### Community 43 - "draw_geometry.js"
Cohesion: 0.29
Nodes (10): distToSegment(), getHandles(), getShapeCoords(), hitTestShape(), pointInRect(), positionBox(), pToY(), rayEnd() (+2 more)

### Community 44 - "FibDiv institutional Fibonacci grid"
Cohesion: 0.18
Nodes (12): Exception rule: fast retrace to 0.618, FibDiv institutional Fibonacci grid, Grid completion/cancellation (-0.618 touch, break of 1), RSI divergence only inside Fibo take-profit zone, Target zones by correction depth, Three correction candles rule, Zone -0.18 / -0.27 (profit-taking / reversal), POI zones instead of horizontal levels; Order Flow dominance (+4 more)

### Community 45 - "test_server_scheduler.py"
Cohesion: 0.18
Nodes (4): levels(), calculate(), calculate(), calculate()

### Community 46 - "test_live_net.py"
Cohesion: 0.21
Nodes (4): check(), main(), RawBook, run_mode()

### Community 47 - "Handler"
Cohesion: 0.26
Nodes (4): Handler, live_status(), markup_status(), _tick_payload_locked()

### Community 48 - "draw_props.js"
Cohesion: 0.33
Nodes (10): applyTemplate(), createPropsPanel(), hideProps(), injectPropsStyles(), mountTemplatePicker(), showProps(), applyColor(), buildPalette() (+2 more)

### Community 49 - "Правила проекта (CLAUDE.md)"
Cohesion: 0.20
Nodes (9): FVG (Fair Value Gap) imbalance, Three FVG selection rules (session, BOS+hold, 'why'), IFVG (inversion FVG), Approach scenarios: liquidity 'christmas tree' vs 'volume' impulse, Trade 1: short via IFVG after PXV sweep with EMA bouquet, Trade 2: risky short without liquidity shelf, manual exit, PXV level (volume level, pXWv family), BTCUSDT trading day breakdown (levels, POI, MTF entries) (+1 more)

### Community 50 - "BTC свинг-анализ 1W→1D"
Cohesion: 0.22
Nodes (11): Nemotron answer: pivots_33 v1, pivots_33 generated code (v1), RULE33 constant and pivot_known, Nemotron answer: pivots_33 v2, pivots_33 generated code (v2), RULE33 constant and pivot_known, Nemotron answer: pivots_33 v3, pivots_33 generated code (v3) (+3 more)

### Community 51 - "Community 51"
Cohesion: 0.18
Nodes (11): D S order blocks, DAL levels and Smart Money architecture, dal_levels_html.py and dal_levels_template.html, Liquidity and EQH EQL, tW XWv pXWv 2pXWv XDv eXDv, UTC calendar periods, VAH POC VAL, Volume Profile (+3 more)

### Community 52 - "check_poi.py"
Cohesion: 0.18
Nodes (9): FibDiv, FibDiv main against with, find_poi_v2, Points of interest (yellow zones, dal_poi.py), Methodology implementation backlog, Multi-timeframe context card, Range and deviations, RSI and divergence (+1 more)

### Community 53 - "Зона интереса старшего ТФ (СТФ)"
Cohesion: 0.18
Nodes (10): Урок 1 (часть 2): Логика POI, предвзятость, разбор вопросов (OPUSDT, POLUSDT), Горизонтальные уровни на 1W перед зонами на 1D, Зона интереса старшего ТФ (СТФ), Фильтр значимых зон и безопасный ретест, Манипулятивный вынос над верхней зоной, Стили торговли: скальпинг, интрадей, свинг, Фейк-слом / снятие ликвидности, Терминология H, L, HH, HL, LL, LH (+2 more)

### Community 54 - "Движок FibDiv"
Cohesion: 0.38
Nodes (8): check_fib(), check_fvg(), check_structure(), main(), ms(), norm_key(), series(), shot_time()

### Community 55 - "Zone holds until body close beyond; wick pierces allowed"
Cohesion: 0.20
Nodes (9): FVG / iFVG / BPR, Zone holds until body close beyond; wick pierces allowed, POI inside impulse; broken zone flips role on retest, LTF entry model: break zone then enter on retest, Aggressive break, Break confirmation, Break types and Fibonacci targets, OTE premium discount (+1 more)

### Community 56 - "draw_events.js"
Cohesion: 0.49
Nodes (9): bindEvents(), cancelDraft(), finishPath(), isControlTarget(), onDblClick(), onKeyDown(), onMouseDown(), onMouseMove() (+1 more)

### Community 57 - ".series"
Cohesion: 0.29
Nodes (5): cacheKey(), htfBarIndex(), MTFEMA, lastClosedIndex(), tfToMin()

### Community 58 - "POI HTF и v2"
Cohesion: 0.20
Nodes (10): Algorithmic AI levels (strips), Fractal liquidity, Killzone (session overlap), Manipulation windows (Frankfurt, US open 16:30, NY AM/PM, last Asia hour, 14:00), SCOB (Single Candle Order Block), SundayOpen / CME weekly open level, Demand / Supply zones, Scob (single candle order block) (+2 more)

### Community 59 - "OTE сетка на структурном импульсе"
Cohesion: 0.20
Nodes (10): Переключение предвзятости после BOS, Слом структуры (BOS), Требования к телам свечей (открытие и закрытие выше/ниже), ДЗ по структуре: маркеры хаев/лоев и линии слома, Правило структурной вершины 3+3, Подозрение на слом (SMS), Сильные и слабые вершины, Дискаунт восходящего импульса (+2 more)

### Community 60 - "DAL levels = Volume Profile (VAH/POC/VAL) on UTC calendar periods"
Cohesion: 0.22
Nodes (5): DAL_v2.pine TradingView indicator, PoC swing (volume POC of senior impulse), Profile parameters (VA 72%, ~150 bins, UTC, Monday anchor), Fixed Range Volume Profile / POC target, Урок 1: Технический анализ, вершины, зоны интереса (POI)

### Community 61 - "app_bootstrap.js"
Cohesion: 0.22
Nodes (7): Dashboard application, Dashboard drawing tools, MTF EMA, SSE stream and tick fallback, Chart overlay and RSI pane, Indicator and settings dialogs, Live dashboard page

### Community 62 - "DAL Pine и FibDiv-правила"
Cohesion: 0.31
Nodes (3): build_fvgs(), find_fvgs(), _life()

### Community 63 - "Урок 2: слом структуры"
Cohesion: 0.22
Nodes (9): app.js (скрипт дашборда), DAL Chart live (страница дашборда), Модальное окно индикаторов, lightweight-charts.js, Боковая панель Уровни DAL / FibDiv, Панель таймфреймов #tfs, CHART_TFS / TF_BARS (dal_levels.py), TFLIST / TF_NAME (dashboard/app.js) (+1 more)

### Community 64 - "Zone of interest (POI) 1W/1D"
Cohesion: 0.22
Nodes (8): 100/200 EMA filter on 1D, Market cycles and zone confirmation, Zone of interest (POI) 1W/1D, Range (boxing) and three scenarios, BTCUSDT swing analysis algorithm (1W->1D->4H), POI extreme-and-body rule, FVG validity: body close beyond edge required, Model 5: Stupenka (EMA / AI level break and retest)

### Community 65 - "Урок 2: терминология"
Cohesion: 0.22
Nodes (9): Two trendline types: global HTF and supporting correction, Safe LTF entry via double/triple sweep + RSI divergence + Shift break + FVG, Shift (early LTF structure break), Crooked TDP traded with strong POI confluence, Model 1: TDP (Three Drives Pattern / ending wedge), Model 3: break of supporting trendline in POI, Five MTF entry models, Premium/Discount context (short above 0.5, long below 0.5) (+1 more)

### Community 66 - "Правила удержания зон"
Cohesion: 0.25
Nodes (8): Homework: yellow rectangles with arrows to anchor candle bodies, Higher-timeframe zone priority, matryoshka nesting, High and Low may share one POI corridor; no width limit, No trading when squeezed between opposite zones, Point of Interest (POI) zone, Урок 2 (часть 1): Структура движения цены, введение, Внешняя и внутренняя структура (матрёшка ТФ), Структура движения цены

### Community 67 - "Предвзятость (Bias)"
Cohesion: 0.22
Nodes (9): Предполагаемая зона в точке остановки импульса, Предвзятость (Bias), Подтверждение и адаптация зоны по второму касанию, Коридор битвы (верхняя вершина и нижний ретест), Импульс против накопления, Запрет лонгов в зоне продавца до пробоя, Зеркальная смена роли зоны (4H чаще чем 1D), Одиночная остановка в импульсе на 1D (+1 more)

### Community 68 - "last_tf_bar"
Cohesion: 0.29
Nodes (6): Nemotron answer: add 1m/3m/1W timeframes patch script, patch_file helper (exact single-occurrence replace), TF list (1m,3m,5m,15m,1h,4h,1D,1W), Weekly bar Monday 00:00 UTC alignment, last_tf_bar(), test_last_tf_bar_matches_resample()

### Community 69 - "Движок FibDiv"
Cohesion: 0.29
Nodes (4): FibDiv OTE 0.618–0.786, FibDiv roles main/against/with/fresh, FibDiv rules (impulse confirmation, 0/1 anchors, targets), Test suite (unit, regression baseline, UI)

### Community 70 - "install.sh"
Cohesion: 0.36
Nodes (7): POI HTF 1W/1D zones (find_poi_htf), POI v2 per Urok1 (find_poi_v2, 3+2 pivots, body bounds), Adapt past-cycle POI to current vertices, Extreme POI: body plus wick at edge of movement, Forecast (assumed) POI after impulse end and two scenarios, POI verification: second vertex, three-touch effect, Min vertices: 1 on HTF, 2 on LTF

### Community 71 - "snapshot_at.py"
Cohesion: 0.36
Nodes (4): span_label(), cache_tf(), h4_at(), main()

### Community 72 - "app_indicator_structure.js"
Cohesion: 0.54
Nodes (7): hline(), paintPdColumn(), paintSess(), paintStructure(), pdLayout(), structOf(), xEnd()

### Community 75 - "Community 75"
Cohesion: 0.32
Nodes (8): 1H 5m 1m structure synchronization, Confirm, External structure, inBoS, Internal structure, POI, Price movement structure lesson, Shift

### Community 76 - "test_live.py"
Cohesion: 0.29
Nodes (4): make_feed(), fetch_1m(), test_confirm_rest_heals_hole_after_sleep(), test_rest_down_goes_to_poll_and_back()

### Community 77 - "os"
Cohesion: 0.43
Nodes (3): fetch5m(), fetch_tf(), get()

### Community 78 - "draw_render.js"
Cohesion: 0.52
Nodes (6): drawLabel(), drawPosition(), drawShape(), drawTextParts(), positionRR(), setLineDash()

### Community 79 - "draw_toolbar.js"
Cohesion: 0.57
Nodes (6): buildToolbar(), setTool(), styleKind(), updateCursor(), updateToolbar(), updateUndoButton()

### Community 80 - "Агент quick-runner"
Cohesion: 0.29
Nodes (7): Counter Fibo (vstrechnaya Fibo) and confluence, Matryoshka effect across timeframes, Fibonacci matryoshka (HTF + counter LTF grid), BPR (Balanced Price Range), Breaker Block, Order Block (OB) two-candle engulfing, Adapted Smart Money philosophy (blocks as variations of one phenomenon)

### Community 81 - "Крипто: блоки, Форекс: FVG"
Cohesion: 0.29
Nodes (6): Base OTE grid (Premium/Discount), Aggressive structure break with FVG (strongest FVG), BOS (Break of Structure), Confirm (structure confirmation level / mirror level), Backtest in TradingView Market Replay, SMS (suspicion of structure shift) and weak low/high

### Community 82 - "build_tools"
Cohesion: 0.29
Nodes (7): Trading sessions (Sydney, Asia, London, New York), Block-in-block entry pattern, Block validity filters (impulse+BOS, no liquidity behind, not mid-range), Market structure HH/HL/LH/LL and 5-candle fractal, BOS ladder across timeframes vs poorly readable structure, Course architecture: sessions, structure, entry models, SMC, Fibonacci, Weekend trading: altcoin selection

### Community 83 - "Агент fast-search"
Cohesion: 0.29
Nodes (5): Buyers/sellers tug-of-war, gates and playing field, Impulses and corrections, Support/resistance levels and role reversal, Vertex (High/Low) candle set rule 3+2, Почему работают зоны 2–3-летней давности (магнит ликвидности)

### Community 86 - "Community 86"
Cohesion: 0.33
Nodes (4): Nemotron CLI generation, coder, fast-search, Nemotron CLI

### Community 87 - "Стоп-лосс"
Cohesion: 0.33
Nodes (3): Trend channel replaces liquidity Christmas-tree, channel_lines(), test_channel_lines_rising_support_and_break()

### Community 90 - "Community 90"
Cohesion: 0.40
Nodes (6): MTF EMA module specification, MTFEMA, MTFEMA.ema, MTFEMA.paint, MTFEMA.renderRows, MTFEMA.series

### Community 91 - "Правила работы агента в проекте BTCLevels"
Cohesion: 0.40
Nodes (4): Генерация крупного кода (`nemotron_cli.py`), Подход к работе и экономия контекста, Правила работы агента в проекте BTCLevels, Правило работы с базой знаний (graphify)

### Community 92 - "Community 92"
Cohesion: 0.40
Nodes (5): 3 + 3 pivots, BoS Confirm SMS Shift inBoS, Market structure, BoS, Break

### Community 93 - "Сессии и блоки"
Cohesion: 0.50
Nodes (3): Правило базы знаний graphify, Nemotron пишет код (nemotron_cli.py), Nemotron пишет код (если есть nemotron_cli.py)

### Community 94 - "Community 94"
Cohesion: 0.40
Nodes (5): numpy 2.5.2, openai 3.19.2, playwright 1.65.2, Python requirements, scipy

### Community 95 - "Community 95"
Cohesion: 0.50
Nodes (4): buildSeries, drawLevels, drawOverlay, paintLabels

### Community 97 - "analyze"
Cohesion: 1.00
Nodes (3): _analyze_with_pivots(), lvl(), struct_ext()

## Knowledge Gaps
- **135 isolated node(s):** `Extreme vertex includes shadow in band`, `Candle step counting for main-direction 3 steps`, `POI band merging into zones (greedy by lower bound)`, `Nemotron answer: find_poi_v2`, `addBox` (+130 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 506 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **26 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `test()` connect `test` to `ui_cases_positions.py`, `ui_cases_indicators.py`, `_versioned_live_cleanup`, `ui_cases_draw_edit.py`, `sys`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `MinuteBook` (e.g. with `_correction_outside_tail()` and `PublicationTests`) actually correct?**
  _`MinuteBook` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Extreme vertex includes shadow in band`, `Candle step counting for main-direction 3 steps`, `POI band merging into zones (greedy by lower bound)` to the rest of the system?**
  _135 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `dal_poi.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05673076923076923 - nodes in this community are weakly interconnected._
- **Why does `DAL levels and Smart Money architecture` connect `Community 51` to `json`, `dal_tools.py`, `Движок FibDiv`, `check_poi.py`, `Zone holds until body close beyond; wick pierces allowed`, `Community 92`, `app_bootstrap.js`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `PublicationTests` (e.g. with `MinuteBook` and `MarkupScheduler`) actually correct?**
  _`PublicationTests` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `test` be split into smaller, more focused modules?**
  _Cohesion score 0.07428571428571429 - nodes in this community are weakly interconnected._
`graphify-out/` находится в рабочем дереве Git; сохраняйте только результаты, которыми намерены поделиться.
