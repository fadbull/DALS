#!/usr/bin/env python3
"""Сверка FibDiv с сетками трейдера на реальных данных Bybit (кэш dal_cache)."""
import datetime as dt
import os
import sys

import numpy as np

HERE = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, HERE)
from dal_fibdiv import find_impulses, evaluate, grids_for_tf  # noqa: E402
from dal_tools import resample_ohlc  # noqa: E402

UTC = dt.timezone.utc


def load(sym, tf):
    return np.load(os.path.join(HERE, "dal_cache", f"{sym}_{tf}.npz"))["k"]


def ts(s):
    return int(dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=UTC).timestamp() * 1000)


def fmt_t(ms):
    return dt.datetime.fromtimestamp(ms / 1000, UTC).strftime("%m-%d %H:%M")


# (название, инструмент, кэш, момент скриншота UTC, что проверяем)
CASES = [
    ("16.09 BTC", "BTCUSDT", "1h", "2026-09-16 10:00", {"0": 76394, "1": 82277}),
    ("15.10 BTC", "BTCUSDT", "1h", "2026-10-15 10:00", {"0": 80898, "1": 86674}),
    ("13.10 BTC", "BTCUSDT", "1h", "2026-10-13 06:00", {"0": 83893, "1": 81007}),
    ("20.11 ETH 15m", "ETHUSDT", "1m", "2026-11-20 09:10", {"1": 1817.80}),
    ("27.11 BTC 1h", "BTCUSDT", "1m", "2026-11-27 07:05", {"-0.18": 62453.4, "-0.27": 62878.9}),
    ("27.11 ETH 4h", "ETHUSDT", "1m", "2026-11-27 06:20", {"0.618": 1761.31}),
]
TFS = [("15m", 15), ("1h", 60), ("4h", 240), ("1D", 1440)]
LOOKBACK = {"15m": 288, "1h": 240, "4h": 180, "1D": 120}


def main():
    for name, sym, src, when, want in CASES:
        k = load(sym, src)
        k = k[k[:, 0] < ts(when)]
        print(f"\n=== {name}  (цель: {want})")
        best = []
        for tf, m in TFS:
            base = 60 if src == "1h" else 1
            if m < base:
                continue
            c = resample_ohlc(k, m) if m != base else k
            c = c[:-1]                                   # только закрытые свечи
            if len(c) < 20:
                continue
            for imp in find_impulses(c[-400:], k=2, size_atr=2.0):
                ev = evaluate(c[-400:], imp)
                lv = ev["levels"]
                err = max(abs(lv[kk] - v) / v for kk, v in want.items())
                best.append((err, tf, imp, ev))
            for g in grids_for_tf(c, tf, lookback=LOOKBACK[tf]):
                err = max(abs(g["levels"][kk] - v) / v for kk, v in want.items()) * 100
                print(f"  {g['role']:>9} {tf:>3}: {g['dir']:>4} 1={g['p1']:.2f} ({fmt_t(g['t1']*1000)}) "
                      f"0={g['p0']:.2f} ({fmt_t(g['t0']*1000)}) {g['rule']}, {g['status']}"
                      f"  → откл. {err:.2f}%")
        best.sort(key=lambda x: x[0])
        for err, tf, imp, ev in best[:3]:
            print(f"  match {tf:>3}: err {err*100:.3f}%  1={imp['p1']:.2f} 0={imp['p0']:.2f} "
                  f"{imp['rule']} alive={ev['alive']} [{ev['status']}]")


if __name__ == "__main__":
    main()
