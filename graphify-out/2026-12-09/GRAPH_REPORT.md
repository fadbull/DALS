# Graph Report - BTCLevels  (2026-12-09)

## Corpus Check
- 65 files · ~135,617 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 25 file(s) not represented in the graph (top: .npz 21, (none) 2, .pine 2)
- WARNING: 25 of 96 files seen (26%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 931 nodes · 1997 edges · 59 communities (47 shown, 12 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 105 edges (avg confidence: 0.84)
- Token cost: 178,235 input · 0 output

## Graph Freshness
- Built from commit: `bf59125a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Дашборд app.js
- FakeBybit
- UI-тесты Playwright
- POI (зоны интереса)
- Движок FibDiv
- Nemotron CLI
- dal_liquidity.py
- Разметка Smart Money и бэктест
- Бэклог дашборда
- Структура рынка (код)
- dal_levels.py
- Анализ структуры (контекст)
- Рендер графика
- dal_server.py
- Nemotron: find_poi_v2
- time
- FVG-движок
- UI-тест: настройки
- FibDiv: правила методички
- DAL Pine и FibDiv-правила
- FibDiv: роли и матрёшка
- DAL-уровни (Volume Profile)
- test_live.py
- Структура: BOS/Confirm
- FVG и сделки
- Nemotron: pivots_33
- Урок 1: зоны интереса
- Сервер: HTTP Handler
- Правила проекта (CLAUDE.md)
- Тесты структуры
- Страница дашборда
- BTC свинг-анализ 1W→1D
- Киллзоны и модели входа
- Урок 1: зоны и предвзятость
- WSClient
- POI HTF и v2
- Структура 3+3
- Встречная Фибо и блоки
- Сессии и блоки
- Урок 2: слом структуры
- Трендовый канал
- Урок 2: терминология
- Правила удержания зон
- Ликвидность и SCOB
- install.sh
- Стоп-лосс
- Агент coder
- Агент fast-search
- Агент quick-runner
- Крипто: блоки, Форекс: FVG
- build_tools
- last_tf_bar
- test_blocks_liq.py
- LiveFeed
- dal_blocks.py
- Backlog of dashboard improvements
- MinuteBook
- test_live_net.py

## God Nodes (most connected - your core abstractions)
1. `test()` - 47 edges
2. `build_tools()` - 22 edges
3. `pivots_33()` - 21 edges
4. `atr()` - 20 edges
5. `grids_for_tf()` - 19 edges
6. `pivots()` - 18 edges
7. `el()` - 18 edges
8. `LiveFeed` - 18 edges
9. `FakeBybit` - 18 edges
10. `build_structure()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `RULE33 constant and pivot_known` --references--> `pivot_known()`  [INFERRED]
  .nemotron/answer_struct33.md → dal_structure.py
- `RULE33 constant and pivot_known` --references--> `pivot_known()`  [INFERRED]
  .nemotron/answer_struct33_v2.md → dal_structure.py
- `RULE33 constant and pivot_known` --references--> `pivot_known()`  [INFERRED]
  .nemotron/answer_struct33_v3.md → dal_structure.py
- `Fixed Range Volume Profile / POC target` --semantically_similar_to--> `DAL levels = Volume Profile (VAH/POC/VAL) on UTC calendar periods`  [INFERRED] [semantically similar]
  methodology/Metodichka_Struktura.md → ALGORITHM.md
- `pivots_33 generated code (v1)` --references--> `pivots_33()`  [EXTRACTED]
  .nemotron/answer_struct33.md → dal_structure.py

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

## Communities (59 total, 12 thin omitted)

### Community 0 - "Дашборд app.js"
Cohesion: 0.06
Nodes (104): Dashboard UX rules (xEnd, label queue, pale fills), api(), applyScale(), applySnapshot(), applyTick(), BK_NAME, boxEnd(), boxMid() (+96 more)

### Community 1 - "FakeBybit"
Cohesion: 0.20
Nodes (9): FakeBybit, make_feed(), test_fallback_to_alt_domain(), test_rest_down_goes_to_poll_and_back(), test_stale_connection_is_dropped(), test_ws_blocked_rest_dedupe_and_return_to_ws(), test_ws_reconnect_after_drop(), test_ws_subscribe_trades_kline_and_ping() (+1 more)

### Community 2 - "UI-тесты Playwright"
Cohesion: 0.06
Nodes (51): all_symbols_and_tfs(), blocks_count_swept_ended(), blocks_filters(), blocks_not_below(), build_page(), channel_visible_by_default(), dal_lines(), fib_auto_chip_off_hides_tf() (+43 more)

### Community 3 - "POI (зоны интереса)"
Cohesion: 0.06
Nodes (32): Points of interest (yellow zones, dal_poi.py), atr(), _bodies(), build_poi(), _dedup(), find_poi(), find_poi_htf(), find_poi_kde() (+24 more)

### Community 4 - "Движок FibDiv"
Cohesion: 0.08
Nodes (38): evaluate(), find_impulses(), grid_levels(), grids_for_tf(), add(), parents(), _key(), latest_grid() (+30 more)

### Community 5 - "Nemotron CLI"
Cohesion: 0.09
Nodes (18): build_client(), build_prompt(), chat_completion(), extract_code(), main(), parse_args(), read_text(), run_script() (+10 more)

### Community 6 - "dal_liquidity.py"
Cohesion: 0.22
Nodes (6): Liquidity: fractals, EQH/EQL, PDH/PDL sweep, Task 5: Liquidity ! / V, build_liquidity(), equal_levels(), fractal_pools(), trend_liquidity()

### Community 7 - "Разметка Smart Money и бэктест"
Cohesion: 0.09
Nodes (19): Smart Money markup (dal_tools.py), main(), ob_events(), placebo(), resample(), run(), stats(), volume_profile() (+11 more)

### Community 8 - "Бэклог дашборда"
Cohesion: 0.14
Nodes (16): Task 11: CME Open and Sunday Open, Backtest of formalized setup (~+0.11 R after costs), Confirmed vs hypothesis table, Role of DAL levels: obstacle map, Numbered entry models (#1 stairs, #2 SMT and break), Fibonacci grid (0 ... 1, OTE, targets -0.18/-0.27/-0.618), Fib Div nesting (large vs small grid), FTA (First Trouble Area) (+8 more)

### Community 9 - "Структура рынка (код)"
Cohesion: 0.19
Nodes (9): build_structure(), _finish(), _line(), running_extreme(), shift_level(), trendlines(), _weak_alive(), zone_of() (+1 more)

### Community 10 - "dal_levels.py"
Cohesion: 0.15
Nodes (12): build_html(), fetch_daily(), fetch_klines(), get_lib(), http_bytes(), load_klines(), main(), resample() (+4 more)

### Community 11 - "Анализ структуры (контекст)"
Cohesion: 0.13
Nodes (7): analyze(), pivots(), zigzag(), pivot_known(), pivots_33(), pivot_known(), pivots_33()

### Community 12 - "Рендер графика"
Cohesion: 0.12
Nodes (19): addBox, addLine, applyScale, bindVerticalPan, buildSeries, DAL levels (VAH/POC/VAL volume profile), DATA (symbols, candles, levels, tools), drawLevels (+11 more)

### Community 13 - "dal_server.py"
Cohesion: 0.19
Nodes (11): fetch_tick_size(), emit_once(), emitter(), log(), loop(), main(), QuietServer, rebuild_candles() (+3 more)

### Community 14 - "Nemotron: find_poi_v2"
Cohesion: 0.11
Nodes (9): Nemotron answer: find_poi_v2, Extreme vertex includes shadow in band, find_poi_v2 generated code, Candle step counting for main-direction 3 steps, POI band merging into zones (greedy by lower bound), pivots_33(), find_poi_v2(), test_rule33_lesson3_counter_candles() (+1 more)

### Community 15 - "time"
Cohesion: 0.60
Nodes (3): fetch5m(), fetch_tf(), get()

### Community 16 - "FVG-движок"
Cohesion: 0.18
Nodes (10): build_fvgs(), find_fvgs(), _life(), bars(), test_bpr(), test_fvg_wick_does_not_kill(), test_ifvg_vs_worked_out(), test_inbos_inside_correction() (+2 more)

### Community 18 - "FibDiv: правила методички"
Cohesion: 0.18
Nodes (12): Exception rule: fast retrace to 0.618, FibDiv institutional Fibonacci grid, Grid completion/cancellation (-0.618 touch, break of 1), RSI divergence only inside Fibo take-profit zone, Target zones by correction depth, Three correction candles rule, Zone -0.18 / -0.27 (profit-taking / reversal), POI zones instead of horizontal levels; Order Flow dominance (+4 more)

### Community 19 - "DAL Pine и FibDiv-правила"
Cohesion: 0.17
Nodes (6): DAL_v2.pine TradingView indicator, FibDiv rules (impulse confirmation, 0/1 anchors, targets), PoC swing (volume POC of senior impulse), Profile parameters (VA 72%, ~150 bins, UTC, Monday anchor), Test suite (unit, regression baseline, UI), Fixed Range Volume Profile / POC target

### Community 20 - "FibDiv: роли и матрёшка"
Cohesion: 0.18
Nodes (10): FibDiv roles main/against/with/fresh, Homework: yellow rectangles with arrows to anchor candle bodies, Higher-timeframe zone priority, matryoshka nesting, High and Low may share one POI corridor; no width limit, No trading when squeezed between opposite zones, Point of Interest (POI) zone, Min vertices: 1 on HTF, 2 on LTF, Урок 2 (часть 1): Структура движения цены, введение (+2 more)

### Community 21 - "DAL-уровни (Volume Profile)"
Cohesion: 0.29
Nodes (4): compute_levels(), periods(), ms(), run()

### Community 22 - "test_live.py"
Cohesion: 0.13
Nodes (8): Nemotron answer: add 1m/3m/1W timeframes patch script, patch_file helper (exact single-occurrence replace), TF list (1m,3m,5m,15m,1h,4h,1D,1W), Weekly bar Monday 00:00 UTC alignment, Live data pipeline (WS, ws-alt, REST, poll fallback), dal_server.py + dashboard/ (snapshot/tick/status endpoints), last_tf_bar(), test_last_tf_bar_matches_resample()

### Community 23 - "Структура: BOS/Confirm"
Cohesion: 0.17
Nodes (11): Base OTE grid (Premium/Discount), Two trendline types: global HTF and supporting correction, Aggressive structure break with FVG (strongest FVG), BOS (Break of Structure), Confirm (structure confirmation level / mirror level), Backtest in TradingView Market Replay, Safe LTF entry via double/triple sweep + RSI divergence + Shift break + FVG, Shift (early LTF structure break) (+3 more)

### Community 24 - "FVG и сделки"
Cohesion: 0.20
Nodes (9): FVG (Fair Value Gap) imbalance, Three FVG selection rules (session, BOS+hold, 'why'), IFVG (inversion FVG), Approach scenarios: liquidity 'christmas tree' vs 'volume' impulse, Trade 1: short via IFVG after PXV sweep with EMA bouquet, Trade 2: risky short without liquidity shelf, manual exit, PXV level (volume level, pXWv family), BTCUSDT trading day breakdown (levels, POI, MTF entries) (+1 more)

### Community 25 - "Nemotron: pivots_33"
Cohesion: 0.24
Nodes (10): Nemotron answer: pivots_33 v1, pivots_33 generated code (v1), RULE33 constant and pivot_known, Nemotron answer: pivots_33 v2, pivots_33 generated code (v2), RULE33 constant and pivot_known, Nemotron answer: pivots_33 v3, pivots_33 generated code (v3) (+2 more)

### Community 26 - "Урок 1: зоны интереса"
Cohesion: 0.20
Nodes (7): Урок 1: Технический анализ, вершины, зоны интереса (POI), Support/resistance levels and role reversal, Урок 1 (часть 2): Логика POI, предвзятость, разбор вопросов (OPUSDT, POLUSDT), Зона интереса старшего ТФ (СТФ), Фильтр значимых зон и безопасный ретест, Почему работают зоны 2–3-летней давности (магнит ликвидности), Стили торговли: скальпинг, интрадей, свинг

### Community 27 - "Сервер: HTTP Handler"
Cohesion: 0.33
Nodes (3): Handler, live_status(), tick_payload()

### Community 28 - "Правила проекта (CLAUDE.md)"
Cohesion: 0.28
Nodes (6): Правило базы знаний graphify, Nemotron пишет код (nemotron_cli.py), Nemotron пишет код (если есть nemotron_cli.py), Задача: зоны интереса find_poi_v2, Методичка: Урок 1. Зоны интереса, pivots_33(c, n_counter) интерфейс

### Community 29 - "Тесты структуры"
Cohesion: 0.19
Nodes (9): analyze(), pivots(), zigzag(), path(), test_build_structure_smoke(), test_confirm_then_bos(), test_labels(), test_sms_weak_low() (+1 more)

### Community 30 - "Страница дашборда"
Cohesion: 0.22
Nodes (9): app.js (скрипт дашборда), DAL Chart live (страница дашборда), Модальное окно индикаторов, lightweight-charts.js, Боковая панель Уровни DAL / FibDiv, Панель таймфреймов #tfs, CHART_TFS / TF_BARS (dal_levels.py), TFLIST / TF_NAME (dashboard/app.js) (+1 more)

### Community 31 - "BTC свинг-анализ 1W→1D"
Cohesion: 0.22
Nodes (8): 100/200 EMA filter on 1D, Market cycles and zone confirmation, Zone of interest (POI) 1W/1D, Range (boxing) and three scenarios, BTCUSDT swing analysis algorithm (1W->1D->4H), POI extreme-and-body rule, FVG validity: body close beyond edge required, Model 5: Stupenka (EMA / AI level break and retest)

### Community 32 - "Киллзоны и модели входа"
Cohesion: 0.22
Nodes (9): Algorithmic AI levels (strips), Killzone (session overlap), Manipulation windows (Frankfurt, US open 16:30, NY AM/PM, last Asia hour, 14:00), SundayOpen / CME weekly open level, Crooked TDP traded with strong POI confluence, Model 1: TDP (Three Drives Pattern / ending wedge), Model 4: M1 divergence at AI volume level, Five MTF entry models (+1 more)

### Community 33 - "Урок 1: зоны и предвзятость"
Cohesion: 0.22
Nodes (9): Предполагаемая зона в точке остановки импульса, Коридор битвы (верхняя вершина и нижний ретест), Предвзятость (Bias), Подтверждение и адаптация зоны по второму касанию, Импульс против накопления, Запрет лонгов в зоне продавца до пробоя, Зеркальная смена роли зоны (4H чаще чем 1D), Одиночная остановка в импульсе на 1D (+1 more)

### Community 34 - "WSClient"
Cohesion: 0.21
Nodes (4): WSClient, WSClosed, test_proxy_connect(), proxy()

### Community 35 - "POI HTF и v2"
Cohesion: 0.48
Nodes (6): POI HTF 1W/1D zones (find_poi_htf), POI v2 per Urok1 (find_poi_v2, 3+2 pivots, body bounds), Adapt past-cycle POI to current vertices, Extreme POI: body plus wick at edge of movement, Forecast (assumed) POI after impulse end and two scenarios, POI verification: second vertex, three-touch effect

### Community 36 - "Структура 3+3"
Cohesion: 0.29
Nodes (6): Structure: HH/HL/LH/LL, BOS, Confirm, SMS, Shift, Structure 3+3 swing rule (pivots_33), Task 2: Structure + FVG, Buyers/sellers tug-of-war, gates and playing field, Impulses and corrections, Vertex (High/Low) candle set rule 3+2

### Community 37 - "Встречная Фибо и блоки"
Cohesion: 0.29
Nodes (7): Counter Fibo (vstrechnaya Fibo) and confluence, Matryoshka effect across timeframes, Fibonacci matryoshka (HTF + counter LTF grid), BPR (Balanced Price Range), Breaker Block, Order Block (OB) two-candle engulfing, Adapted Smart Money philosophy (blocks as variations of one phenomenon)

### Community 38 - "Сессии и блоки"
Cohesion: 0.29
Nodes (7): Trading sessions (Sydney, Asia, London, New York), Block-in-block entry pattern, Block validity filters (impulse+BOS, no liquidity behind, not mid-range), Market structure HH/HL/LH/LL and 5-candle fractal, BOS ladder across timeframes vs poorly readable structure, Course architecture: sessions, structure, entry models, SMC, Fibonacci, Weekend trading: altcoin selection

### Community 39 - "Урок 2: слом структуры"
Cohesion: 0.29
Nodes (7): Переключение предвзятости после BOS, Слом структуры (BOS), Требования к телам свечей (открытие и закрытие выше/ниже), ДЗ по структуре: маркеры хаев/лоев и линии слома, Правило структурной вершины 3+3, Подозрение на слом (SMS), Сильные и слабые вершины

### Community 40 - "Трендовый канал"
Cohesion: 0.33
Nodes (3): Trend channel replaces liquidity Christmas-tree, channel_lines(), test_channel_lines_rising_support_and_break()

### Community 41 - "Урок 2: терминология"
Cohesion: 0.33
Nodes (6): Горизонтальные уровни на 1W перед зонами на 1D, Манипулятивный вынос над верхней зоной, Фейк-слом / снятие ликвидности, Терминология H, L, HH, HL, LL, LH, Восходящая и нисходящая структуры, Смена направления структуры (резкая и плавная)

### Community 42 - "Правила удержания зон"
Cohesion: 0.40
Nodes (4): FVG / iFVG / BPR, Zone holds until body close beyond; wick pierces allowed, POI inside impulse; broken zone flips role on retest, LTF entry model: break zone then enter on retest

### Community 43 - "Ликвидность и SCOB"
Cohesion: 0.40
Nodes (5): Fractal liquidity, SCOB (Single Candle Order Block), Demand / Supply zones, Scob (single candle order block), Golden rule: target of arrival and target of departure (liquidity)

### Community 52 - "test_blocks_liq.py"
Cohesion: 0.31
Nodes (9): find_blocks(), bars(), test_breaker(), test_demand_multi_candle(), test_fractal_swept_and_eq(), test_ob_with_sweep(), test_ob_without_sweep_flagged(), test_scob() (+1 more)

### Community 55 - "dal_blocks.py"
Cohesion: 0.17
Nodes (6): Backtest OB-as-POI setup with placebo, Order blocks D/S (OB, Demand/Supply, SCOB, Breaker), Task 4: Blocks D/S, build_blocks(), _life(), _swept_left()

### Community 56 - "Backlog of dashboard improvements"
Cohesion: 0.20
Nodes (12): Backlog of dashboard improvements, KandlView UX reference, Seven trader methodichki (source), Task 0: KandlView-style dashboard framework, Task 10: RSI with divergence, Task 1: FibDiv, Task 3: Yellow zones of interest, Task 6: Range (sideways) (+4 more)

### Community 58 - "test_live_net.py"
Cohesion: 0.31
Nodes (6): fetch_1m(), http_json(), check(), main(), RawBook, run_mode()

## Knowledge Gaps
- **91 isolated node(s):** `addBox`, `addLine`, `applyScale`, `bindVerticalPan`, `TradingView Lightweight Charts v4.2.3 (embedded)` (+86 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 328 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `find_poi_v2()` connect `POI (зоны интереса)` to `POI HTF и v2`, `Nemotron: find_poi_v2`, `Разметка Smart Money и бэктест`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **What connects `addBox`, `addLine`, `applyScale` to the rest of the system?**
  _91 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Дашборд app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.05750224618149147 - nodes in this community are weakly interconnected._
- **Why does `POI v2 per Urok1 (find_poi_v2, 3+2 pivots, body bounds)` connect `POI HTF и v2` to `Урок 1: зоны интереса`, `POI (зоны интереса)`, `Структура 3+3`, `FibDiv: роли и матрёшка`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Should `UI-тесты Playwright` be split into smaller, more focused modules?**
  _Cohesion score 0.06009615384615385 - nodes in this community are weakly interconnected._
- **Why does `Backlog of dashboard improvements` connect `Backlog of dashboard improvements` to `Бэклог дашборда`, `Структура 3+3`, `dal_liquidity.py`, `dal_blocks.py`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Should `POI (зоны интереса)` be split into smaller, more focused modules?**
  _Cohesion score 0.061507936507936505 - nodes in this community are weakly interconnected._