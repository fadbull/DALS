# Graph Report - BTCLevels  (2026-12-08)

## Corpus Check
- 66 files · ~138,261 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 26 file(s) not represented in the graph (top: .npz 21, (none) 3, .pine 2)

## Summary
- 937 nodes · 1989 edges · 56 communities (37 shown, 19 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 101 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Дашборд app.js (отрисовка)
- Живой поток Bybit
- UI-тесты дашборда
- Зоны интереса POI
- FibDiv сетки
- Структура и FVG
- Блоки и ликвидность
- Сборка разметки dal_tools
- dal_server.py
- Дашборд: документация
- Тестовый прогон и сеть
- os
- UI-хелперы тестов
- dal_levels.py
- sys
- test_live_net.py
- Модули 16
- Модули 17
- Модули 18
- Модули 19
- Модули 20
- Модули 21
- Модули 22
- Модули 23
- pivots
- Модули 25
- test_live_net.py
- Задача: зоны интереса по методичке «Урок 1. Зоны интереса» (find_poi_v2)
- tools_patch_tf.py
- Metodichka_BTCAnalisZones.md
- Metodichka_FibDiv.md
- Metodichka_KillZones.md
- Metodichka_SMS.md
- Metodichka_Struktura.md
- Metodichka_Urovni.md
- Metodichka_VhodMTF.md
- Urok1_POIZones.md
- Urok1_ZonyInteresa.md
- Urok2_Struktura_ch1.md
- answer_poi_v2.md
- answer_struct33.md
- answer_struct33_v2.md
- answer_struct33_v3.md
- answer_tf.md
- Metodichka_Struktura.md
- Metodichka_Urovni.md
- Metodichka_VhodMTF.md
- coder agent (Sonnet)
- fast-search agent (Haiku)
- quick-runner agent (Haiku)
- Crypto favors blocks; Forex favors FVG

## God Nodes (most connected - your core abstractions)
1. `test()` - 47 edges
2. `build_tools()` - 21 edges
3. `atr()` - 20 edges
4. `grids_for_tf()` - 18 edges
5. `el()` - 18 edges
6. `LiveFeed` - 18 edges
7. `FakeBybit` - 18 edges
8. `pivots()` - 18 edges
9. `cfg()` - 17 edges
10. `find_blocks()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Nemotron пишет код (если есть nemotron_cli.py)` --semantically_similar_to--> `Nemotron пишет код (nemotron_cli.py)`  [INFERRED] [semantically similar]
  claude-setup/CLAUDE.md → CLAUDE.md
- `Распределение работы между моделями (шаблон claude-setup)` --semantically_similar_to--> `Распределение работы между моделями (Opus архитектор)`  [INFERRED] [semantically similar]
  claude-setup/CLAUDE.md → CLAUDE.md
- `Level families tW/XWv/pXWv/2pXWv/XDv/eXDv` --semantically_similar_to--> `PXV level (volume level, pXWv family)`  [INFERRED] [semantically similar]
  ALGORITHM.md → methodology/Metodichka_Urovni.md
- `Volume Profile levels VAH/POC/VAL (DAL)` --semantically_similar_to--> `Fixed Range Volume Profile / POC target`  [INFERRED] [semantically similar]
  ALGORITHM.md → methodology/Metodichka_Struktura.md
- `find_poi_v2()` --calls--> `atr()`  [INFERRED]
  .nemotron/poi_v2.py → dal_fibdiv.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Логика работы от POI: bias, цели, запрет лонгов, смена роли** — methodology_urok1_zonyinteresa_bias, methodology_urok1_zonyinteresa_tp_targets, methodology_urok1_zonyinteresa_no_long_in_seller_zone, methodology_urok1_zonyinteresa_role_reversal [EXTRACTED 0.95]
- **Правила построения и жизненного цикла POI** — methodology_urok1_poizones_poi_body_rule, methodology_urok1_poizones_extreme_poi, methodology_urok1_poizones_poi_verification, methodology_urok1_poizones_poi_adaptation [EXTRACTED 0.95]
- **Кластер слома структуры (слабая вершина, SMS, BOS, фейк-слом)** — methodology_urok2_struktura_ch1_strong_weak_vertex, methodology_urok2_struktura_ch1_sms, methodology_urok2_struktura_ch1_bos, methodology_urok2_struktura_ch1_fake_break [EXTRACTED 0.95]
- **DAL chart overlay rendering flow** — dal_levels_buildseries, dal_levels_drawlevels, dal_levels_drawoverlay, dal_levels_paintlabels [EXTRACTED 1.00]
- **Five MTF entry models** — methodology_metodichka_vhodmtf_model1_tdp, methodology_metodichka_vhodmtf_model2_liq_in_fvg, methodology_metodichka_vhodmtf_model3_trendline_break, methodology_metodichka_vhodmtf_model4_ai_divergence, methodology_metodichka_vhodmtf_model5_stupenka [EXTRACTED 1.00]
- **Цели патча таймфреймов 1m/3m/1W** — nemotron_ctx_tf_chart_tfs, nemotron_ctx_tf_last_tf_bar, nemotron_ctx_tf_rebuild_candles, nemotron_ctx_tf_build_tools, nemotron_ctx_tf_dashboard_tflist [EXTRACTED 1.00]
- **Итерации реализации pivots_33 (v1, v2, v3)** — nemotron_answer_struct33_pivots_33, nemotron_answer_struct33_v2_pivots_33, nemotron_answer_struct33_v3_pivots_33 [EXTRACTED 1.00]
- **Order-block family: OB, Demand/Supply, SCOB (matryoshka)** — methodology_metodichka_sms_order_block, methodology_metodichka_sms_demand_supply, methodology_metodichka_sms_scob [EXTRACTED 1.00]
- **Structure levels BOS/Confirm/SMS/Shift** — methodology_metodichka_struktura_bos, methodology_metodichka_struktura_confirm, methodology_metodichka_struktura_sms, methodology_metodichka_struktura_shift [EXTRACTED 1.00]
- **Trader trade flow (POI, stop/target, entry model, FTA)** — стратегия_trade_algorithm, стратегия_entry_models, стратегия_fta, стратегия_dal_role [EXTRACTED 1.00]
- **Правила Nemotron-кодогенерации в CLAUDE.md** — claude_md_nemotron_codegen_rule, claude_setup_claude_md_nemotron_codegen_rule, zadacha_find_poi_v2_spec [INFERRED 0.85]

## Communities (56 total, 19 thin omitted)

### Community 0 - "Дашборд app.js (отрисовка)"
Cohesion: 0.06
Nodes (103): api(), applyScale(), applySnapshot(), applyTick(), BK_NAME, boxEnd(), boxMid(), buildSeries() (+95 more)

### Community 1 - "Живой поток Bybit"
Cohesion: 0.05
Nodes (19): last_tf_bar(), LiveFeed, MinuteBook, WSClient, WSClosed, FakeBybit, make_feed(), RawBook (+11 more)

### Community 2 - "UI-тесты дашборда"
Cohesion: 0.06
Nodes (32): find_fvgs(), _life(), analyze(), build_structure(), channel_lines(), _finish(), _line(), pivot_known() (+24 more)

### Community 3 - "Зоны интереса POI"
Cohesion: 0.06
Nodes (51): all_symbols_and_tfs(), blocks_count_swept_ended(), blocks_filters(), blocks_not_below(), build_page(), channel_visible_by_default(), dal_lines(), fib_auto_chip_off_hides_tf() (+43 more)

### Community 4 - "FibDiv сетки"
Cohesion: 0.07
Nodes (31): atr(), _bodies(), build_poi(), _dedup(), find_poi(), find_poi_htf(), find_poi_kde(), find_poi_tight() (+23 more)

### Community 5 - "Структура и FVG"
Cohesion: 0.08
Nodes (39): evaluate(), find_impulses(), grid_levels(), grids_for_tf(), add(), parents(), _key(), latest_grid() (+31 more)

### Community 6 - "Блоки и ликвидность"
Cohesion: 0.09
Nodes (21): fetch5m(), fetch_tf(), get(), build_client(), build_prompt(), chat_completion(), extract_code(), main() (+13 more)

### Community 7 - "Сборка разметки dal_tools"
Cohesion: 0.08
Nodes (31): Backlog of dashboard improvements, KandlView UX reference, Seven trader methodichki (source), Task 0: KandlView-style dashboard framework, Task 10: RSI with divergence, Task 11: CME Open and Sunday Open, Task 1: FibDiv, Task 2: Structure + FVG (+23 more)

### Community 8 - "dal_server.py"
Cohesion: 0.12
Nodes (15): find_blocks(), _life(), _swept_left(), build_liquidity(), equal_levels(), fractal_pools(), trend_liquidity(), bars() (+7 more)

### Community 9 - "Дашборд: документация"
Cohesion: 0.11
Nodes (12): build_blocks(), build_fvgs(), build_fibdiv(), build_tools(), daily_to_array(), fib_grid(), find_fvg(), find_ob() (+4 more)

### Community 10 - "Тестовый прогон и сеть"
Cohesion: 0.15
Nodes (13): build_html(), fetch_daily(), fetch_klines(), fetch_tick_size(), get_lib(), http_bytes(), load_klines(), main() (+5 more)

### Community 11 - "os"
Cohesion: 0.12
Nodes (17): Правило базы знаний graphify, Nemotron пишет код (nemotron_cli.py), Nemotron пишет код (если есть nemotron_cli.py), _count_steps_high, _count_steps_low, find_poi_v2, pivot_known (v1), pivots_33 (v1, состояния both/find_low/find_high) (+9 more)

### Community 12 - "UI-хелперы тестов"
Cohesion: 0.20
Nodes (10): emit_once(), emitter(), log(), loop(), main(), QuietServer, rebuild_candles(), refresh_candles() (+2 more)

### Community 13 - "dal_levels.py"
Cohesion: 0.13
Nodes (7): analyze(), pivots(), zigzag(), pivot_known(), pivots_33(), pivot_known(), pivots_33()

### Community 14 - "sys"
Cohesion: 0.12
Nodes (19): addBox, addLine, applyScale, bindVerticalPan, buildSeries, DAL levels (VAH/POC/VAL volume profile), DATA (symbols, candles, levels, tools), drawLevels (+11 more)

### Community 15 - "test_live_net.py"
Cohesion: 0.46
Nodes (5): fetch_1m(), http_json(), check(), main(), run_mode()

### Community 16 - "Модули 16"
Cohesion: 0.18
Nodes (14): dal_fibdiv.py FibDiv grids, FibDiv roles: senior / counter / working / other, Exception rule: fast retrace to 0.618, FibDiv institutional Fibonacci grid, Grid completion/cancellation (-0.618 touch, break of 1), RSI divergence only inside Fibo take-profit zone, Target zones by correction depth, Three correction candles rule (+6 more)

### Community 17 - "Модули 17"
Cohesion: 0.13
Nodes (14): dal_liquidity.py (fractals, EQH/EQL, trend liquidity), DAL_v2.pine TradingView indicator, Level families tW/XWv/pXWv/2pXWv/XDv/eXDv, Volume Profile levels VAH/POC/VAL (DAL), Fractal liquidity, Fixed Range Volume Profile / POC target, Golden rule: target of arrival and target of departure (liquidity), Approach scenarios: liquidity 'christmas tree' vs 'volume' impulse (+6 more)

### Community 18 - "Модули 18"
Cohesion: 0.15
Nodes (15): app.js (скрипт дашборда), DAL Chart live (страница дашборда), Модальное окно индикаторов, lightweight-charts.js, Боковая панель Уровни DAL / FibDiv, Панель таймфреймов #tfs, main (патч-скрипт), patch_file (+7 more)

### Community 20 - "Модули 20"
Cohesion: 0.21
Nodes (13): dal_structure.py (HH/HL/LH/LL, BOS, Confirm, SMS, Shift), Trend channel (channel_lines) / global and support trendlines, Base OTE grid (Premium/Discount), Two trendline types: global HTF and supporting correction, BOS (Break of Structure), Confirm (structure confirmation level / mirror level), Backtest in TradingView Market Replay, Market structure HH/HL/LH/LL and 5-candle fractal (+5 more)

### Community 21 - "Модули 21"
Cohesion: 0.27
Nodes (6): main(), ob_events(), placebo(), resample(), run(), stats()

### Community 22 - "Модули 22"
Cohesion: 0.19
Nodes (13): dal_backtest.py OB-as-POI backtest, dal_blocks.py blocks D/S (OB, Demand/Supply, SCOB, Breaker), Trader methodology (methodology/ docs), Counter Fibo (vstrechnaya Fibo) and confluence, Matryoshka effect across timeframes, Fibonacci matryoshka (HTF + counter LTF grid), Block-in-block entry pattern, Block validity filters (impulse+BOS, no liquidity behind, not mid-range) (+5 more)

### Community 23 - "Модули 23"
Cohesion: 0.22
Nodes (5): compute_levels(), periods(), volume_profile(), ms(), run()

### Community 24 - "pivots"
Cohesion: 0.18
Nodes (11): dal_poi.py POI zones (find_poi_htf, find_poi_v2), Structure 3+3 pivots (pivots_33), POI v2 per Lesson 1 (find_poi_v2), 100/200 EMA filter on 1D, Market cycles and zone confirmation, Zone of interest (POI) 1W/1D, Range (boxing) and three scenarios, BTCUSDT swing analysis algorithm (1W->1D->4H) (+3 more)

### Community 25 - "Модули 25"
Cohesion: 0.27
Nodes (8): dal_fvg.py FVG/iFVG/BPR, BPR (Balanced Price Range), FVG (Fair Value Gap) imbalance, Three FVG selection rules (session, BOS+hold, 'why'), IFVG (inversion FVG), Aggressive structure break with FVG (strongest FVG), Safe LTF entry via double/triple sweep + RSI divergence + Shift break + FVG, Model 2: liquidity sweep inside FVG

### Community 26 - "test_live_net.py"
Cohesion: 0.33
Nodes (3): Handler, live_status(), tick_payload()

### Community 27 - "Задача: зоны интереса по методичке «Урок 1. Зоны интереса» (find_poi_v2)"
Cohesion: 0.22
Nodes (10): Algorithmic AI levels (strips), Killzone (session overlap), Manipulation windows (Frankfurt, US open 16:30, NY AM/PM, last Asia hour, 14:00), SundayOpen / CME weekly open level, Trading sessions (Sydney, Asia, London, New York), Course architecture: sessions, structure, entry models, SMC, Fibonacci, Model 4: M1 divergence at AI volume level, Five MTF entry models (+2 more)

### Community 28 - "tools_patch_tf.py"
Cohesion: 0.22
Nodes (5): Технический анализ (ТА), Зона интереса старшего ТФ (СТФ), Фильтр значимых зон и безопасный ретест, Почему работают зоны 2–3-летней давности (магнит ликвидности), Стили торговли: скальпинг, интрадей, свинг

### Community 29 - "Metodichka_BTCAnalisZones.md"
Cohesion: 0.22
Nodes (8): Алгоритм (точно эти правила), Данные, Задача: зоны интереса по методичке «Урок 1. Зоны интереса» (find_poi_v2), Как проверить, Сигнатура, Цель, Что выдать, Что делать не нужно

### Community 30 - "Metodichka_FibDiv.md"
Cohesion: 0.25
Nodes (8): Исторический максимум (ATH), Зоны интереса внутри импульса, Модель входа на МТФ (пробой и ретест зоны), Пробой зоны и закреп телами, Зеркальная смена роли уровня/зоны, Уровень поддержки/сопротивления, Коридор битвы (верхняя вершина и нижний ретест), Зеркальная смена роли зоны (4H чаще чем 1D)

### Community 31 - "Metodichka_KillZones.md"
Cohesion: 0.25
Nodes (8): Горизонтальные уровни на 1W перед зонами на 1D, Манипулятивный вынос над верхней зоной, Фейк-слом / снятие ликвидности, Терминология H, L, HH, HL, LL, LH, Подозрение на слом (SMS), Сильные и слабые вершины, Восходящая и нисходящая структуры, Смена направления структуры (резкая и плавная)

### Community 32 - "Metodichka_SMS.md"
Cohesion: 0.29
Nodes (7): Предполагаемая зона в точке остановки импульса, Предвзятость (Bias), Подтверждение и адаптация зоны по второму касанию, Импульс против накопления, Запрет лонгов в зоне продавца до пробоя, Одиночная остановка в импульсе на 1D, Цели тейк-профита по зонам интереса

### Community 33 - "Metodichka_Struktura.md"
Cohesion: 0.40
Nodes (5): Приоритет старшего ТФ (матрёшка зон), Запрет торговли при зажатии между зонами, Зона интереса (POI), Внешняя и внутренняя структура (матрёшка ТФ), Структура движения цены

### Community 34 - "Metodichka_Urovni.md"
Cohesion: 0.33
Nodes (6): Правило свечного набора 3+2, Переключение предвзятости после BOS, Слом структуры (BOS), Требования к телам свечей (открытие и закрытие выше/ниже), ДЗ по структуре: маркеры хаев/лоев и линии слома, Правило структурной вершины 3+3

### Community 35 - "Metodichka_VhodMTF.md"
Cohesion: 0.40
Nodes (5): dal_live.py live data (WS/REST/poll fallback), dal_server.py + dashboard/, dal_tools.py Smart Money markup, Dashboard UX drawing rules, tests/ regression and UI test suite (run_all.py)

### Community 36 - "Urok1_POIZones.md"
Cohesion: 0.40
Nodes (5): Покупатели и продавцы (перетягивание каната), Домашнее задание по POI (жёлтые зоны со стрелками), Импульсы и коррекции, Построение POI по телам свечей, Вершина (Хай/Лой)

### Community 37 - "Urok1_ZonyInteresa.md"
Cohesion: 0.67
Nodes (4): Предполагаемая (прогнозная) зона интереса, Экстремумная зона интереса (с тенью), Адаптация зон прошлых циклов, Верификация POI (три касания)

## Knowledge Gaps
- **87 isolated node(s):** `_count_steps_high`, `_count_steps_low`, `pivot_known (v1)`, `pivot_known (v2)`, `pivot_known (v3)` (+82 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 338 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **19 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `dal_server.py + dashboard/` connect `Metodichka_VhodMTF.md` to `Тестовый прогон и сеть`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._
- **What connects `_count_steps_high`, `_count_steps_low`, `pivot_known (v1)` to the rest of the system?**
  _87 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Дашборд app.js (отрисовка)` be split into smaller, more focused modules?**
  _Cohesion score 0.05824175824175824 - nodes in this community are weakly interconnected._
- **Why does `dal_tools.py Smart Money markup` connect `Metodichka_VhodMTF.md` to `Модули 16`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._
- **Should `Живой поток Bybit` be split into smaller, more focused modules?**
  _Cohesion score 0.05246913580246913 - nodes in this community are weakly interconnected._
- **Why does `dal_fibdiv.py FibDiv grids` connect `Модули 16` to `Metodichka_VhodMTF.md`, `Модули 22`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._
- **Should `UI-тесты дашборда` be split into smaller, more focused modules?**
  _Cohesion score 0.06400409626216078 - nodes in this community are weakly interconnected._