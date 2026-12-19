#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DAL — Dynamic Algorithmic Levels
================================
Считает 18 уровней (6 семейств × VAH/POC/VAL) по данным Bybit и собирает
самодостаточную HTML-страницу с графиком TradingView Lightweight Charts.

Семейства (профиль объёма на календарных периодах, границы по UTC):
    tW     — текущая неделя (развивающийся профиль, Пн 00:00 UTC → сейчас)
    XWv    — прошлая закрытая неделя
    pXWv   — неделя −2
    2pXWv  — неделя −3
    XDv    — прошлый закрытый день (00:00–24:00 UTC)
    eXDv   — день −2

ИСТОЧНИК ДАННЫХ — 1-минутные свечи Bybit.
Тики проверялись и оказались ХУЖЕ: на выборке из 24 скриншотов тиковый
профиль дал среднюю ошибку 33 $, минутный — 23 $. Причина в том, что
оригинальный индикатор размазывает объём бара по его диапазону [low, high],
и это сглаживание — часть алгоритма, а не потеря точности.

Запуск:
    python3 dal_levels.py                      # всё по умолчанию
    python3 dal_levels.py --print              # только числа в консоль
    python3 dal_levels.py --days 31 --out my.html
    python3 dal_levels.py --symbols BTCUSDT ETHUSDT

Повторные запуски быстрые: минутки кэшируются в ./dal_cache/, докачиваются
только новые свечи.

Реализация вынесена в соседние модули; этот файл сохраняет прежний Python API
и остаётся точкой входа CLI.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
import time

from dal_levels_data import (
    API, CHART_TFS, COLORS, DAY_MS, DEFAULT_SYMBOLS, FAMILIES, FAMILY_TITLE,
    LIB_URL, TF_BARS, UTC, WEEK_MS, compute_levels, fetch_1m, fetch_daily,
    fetch_klines, fetch_tick_size, http_bytes, http_json, load_klines, periods,
    resample, volume_profile,
)
from dal_levels_html import HTML_TEMPLATE, build_html, get_lib

try:
    from dal_tools import build_tools
except ImportError:                                     # noqa: BLE001
    build_tools = None


def span_label(t0: int, t1: int) -> str:
    a = dt.datetime.fromtimestamp(t0 / 1000, UTC)
    b = dt.datetime.fromtimestamp((t1 - 1) / 1000, UTC)
    if a.date() == b.date():
        return f"{a:%d.%m}"
    return f"{a:%d.%m}–{b:%d.%m}"


def main() -> int:
    ap = argparse.ArgumentParser(description="DAL — расчёт уровней и HTML-график")
    ap.add_argument("--symbols", nargs="+", default=DEFAULT_SYMBOLS, help="тикеры Bybit linear")
    ap.add_argument("--days", type=int, default=31, help="глубина минуток (нужно ≥29)")
    ap.add_argument("--rows", type=int, default=150, help="корзин в профиле")
    ap.add_argument("--va", type=float, default=72.0, help="Value Area, %%")
    ap.add_argument("--edge", action="store_true", help="границы VAH/VAL по краю корзины, а не по центру")
    ap.add_argument("--out", default="dal_levels.html", help="выходной HTML")
    ap.add_argument("--cache", default="dal_cache", help="папка кэша")
    ap.add_argument("--print", dest="only_print", action="store_true", help="только вывести числа")
    ap.add_argument("--refresh-lib", action="store_true", help="перекачать Lightweight Charts")
    args = ap.parse_args()

    if args.days < 29:
        print(f"! --days {args.days}: для недельных уровней нужно минимум 29 дней", file=sys.stderr)

    now_ms = int(time.time() * 1000)
    centre = not args.edge
    payload: dict[str, dict] = {}

    print(f"Расчёт на {dt.datetime.fromtimestamp(now_ms/1000, UTC):%d.%m.%Y %H:%M} UTC")
    for sym in args.symbols:
        print(f"\n{sym}")
        k = load_klines(sym, args.days, args.cache)
        if len(k) < 1000:
            print(f"  ! мало данных ({len(k)}), пропускаю")
            continue

        tick = fetch_tick_size(sym)
        prec = max(0, len(f"{tick:.10f}".rstrip("0").split(".")[1])) if tick < 1 else 0
        levels = compute_levels(k, now_ms, args.rows, args.va, centre)

        for f in FAMILIES:
            lv = levels[f]
            lv["span"] = span_label(lv["from"], lv["to"])
            if args.only_print or True:
                mark = "" if lv["complete"] else "   ← мало данных"
                if lv["complete"]:
                    print(f"  {f:6s} {lv['span']:>12s}  VAH {lv['VAH']:>12,.{prec}f}"
                          f"  POC {lv['POC']:>12,.{prec}f}  VAL {lv['VAL']:>12,.{prec}f}")
                else:
                    print(f"  {f:6s} {lv['span']:>12s}{mark}")

        if args.only_print:
            continue

        daily = fetch_daily(sym, TF_BARS[1440])
        candles = {str(m): resample(k, m, TF_BARS[m]) for _, m in CHART_TFS if m not in (1440, 10080)}
        candles["1440"] = daily if daily else resample(k, 1440, TF_BARS[1440])
        weekly = fetch_klines(sym, "W", 400)
        candles["10080"] = [{"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]), "low": float(r[3]),
                             "close": float(r[4]), "volume": float(r[5])} for r in weekly[-TF_BARS[10080]:]] if weekly is not None else []
        tools = {}
        if build_tools is not None:
            try:
                tools = build_tools(k, now_ms, daily, w_long=weekly)
                nz = len(tools.get("zones", []))
                print(f"  разметка: {nz} зон (OB+FVG), фибо "
                      f"{'есть' if tools.get('fib_main') else 'нет'}, "
                      f"{len(tools.get('sessions', {}))} сессионных уровней")
            except Exception as exc:                    # noqa: BLE001
                print(f"  ! разметка не построена: {exc}")
        payload[sym] = {
            "tools": tools,
            "label": sym.replace("USDT", "") + "USDT.P",
            "precision": prec,
            "minMove": tick,
            "levels": {f: {kk: levels[f][kk] for kk in
                           ("VAH", "POC", "VAL", "complete", "span", "bars")} for f in FAMILIES},
            "candles": candles,
        }

    if args.only_print:
        return 0
    if not payload:
        print("Нечего выводить.", file=sys.stderr)
        return 1

    lib = get_lib(args.cache, args.refresh_lib)
    stamp = dt.datetime.fromtimestamp(now_ms / 1000, UTC).strftime("%d.%m.%Y %H:%M UTC")
    html = build_html(payload, lib, args.rows, args.va, stamp, "5")

    out = os.path.abspath(args.out)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nHTML: {out}  ({len(html)/1048576:.1f} МБ, открывается без интернета)")
    return 0

if __name__ == "__main__":
    sys.exit(main())
