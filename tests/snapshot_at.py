#!/usr/bin/env python3
"""
Снимок данных дашборда «как было в момент T» — из кэша минуток.
Нужен, чтобы сравнивать разметку с историческими скриншотами трейдера.

    python3 tests/snapshot_at.py "2026-11-24 10:30" out.json BTCUSDT ETHUSDT
"""
import datetime as dt
import json
import os
import sys

import numpy as np

HERE = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, HERE)
from dal_levels import (compute_levels, resample, fetch_daily, FAMILIES, CHART_TFS,  # noqa: E402
                        TF_BARS, span_label, fetch_klines)
from dal_tools import build_tools  # noqa: E402

UTC = dt.timezone.utc


DAY_MS = 86_400_000


def cache_tf(sym, tf):
    """Длинные D/W из dal_cache (для зон интереса 1D/1W); нет файла — None."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dal_cache", f"{sym}_{tf}.npz")
    return np.load(p)["k"] if os.path.exists(p) else None


def h4_at(sym, now):
    """4h-история на момент now (5m-кэш + минутки) — как fetch_klines у сервера."""
    sys.path.insert(0, os.path.dirname(__file__))
    import check_vs_trader as C
    return C.series(sym, 240, now)[-1000:]


def main():
    when, out = sys.argv[1], sys.argv[2]
    syms = sys.argv[3:] or ["BTCUSDT"]
    now = int(dt.datetime.strptime(when, "%Y-%m-%d %H:%M").replace(tzinfo=UTC).timestamp() * 1000)
    res = {}
    for sym in syms:
        k = np.load(os.path.join(HERE, "dal_cache", f"{sym}_1m.npz"))["k"]
        k = k[k[:, 0] < now]
        daily = [d for d in fetch_daily(sym, 400) if d["time"] * 1000 < now]
        if daily:
            day0 = now // 86_400_000 * 86_400_000
            m = k[:, 0] >= day0
            if m.any() and daily[-1]["time"] * 1000 == day0:
                daily[-1] = {"time": day0 // 1000, "open": float(k[m][0, 1]), "high": float(k[m, 2].max()),
                             "low": float(k[m, 3].min()), "close": float(k[m][-1, 4])}
        levels = compute_levels(k, now, 150, 72.0, True)
        for f in FAMILIES:
            levels[f]["span"] = span_label(levels[f]["from"], levels[f]["to"])
        candles = {str(mm): resample(k, mm, TF_BARS[mm]) for _, mm in CHART_TFS if mm not in (1440, 10080)}
        candles["1440"] = daily
        w_raw = cache_tf(sym, "W")
        if w_raw is None or not len(w_raw) or int(w_raw[-1, 0]) + 7 * DAY_MS < now:
            w_raw = fetch_klines(sym, "W", 400)
        w_raw = w_raw[w_raw[:, 0] < now].copy() if len(w_raw) else w_raw
        if len(w_raw):
            wk0 = int(w_raw[-1, 0])
            m = k[:, 0] >= max(wk0, 0)
            if m.any() and wk0 + 7 * DAY_MS > now:
                w_raw[-1, 2] = float(k[m, 2].max())
                w_raw[-1, 3] = float(k[m, 3].min())
                w_raw[-1, 4] = float(k[m][-1, 4])
                w_raw[-1, 5] = float(k[m, 5].sum())
        candles["10080"] = [{"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]), "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])} for r in w_raw if int(r[0]) < now] if w_raw is not None else []
        tick = 0.1 if sym.startswith("BTC") else 0.01
        res[sym] = {"label": sym + ".P", "precision": 1 if tick == 0.1 else 2, "minMove": tick,
                    "levels": {f: {kk: levels[f][kk] for kk in ("VAH", "POC", "VAL", "complete", "span", "bars")}
                               for f in FAMILIES},
                    "tools": build_tools(k, now, daily, h4_at(sym, now), cache_tf(sym, "D"), w_raw), "candles": candles}
    json.dump({"symbols": res, "markupRev": 1, "ts": now // 1000, "config": {"va": 72, "rows": 150}},
              open(out, "w"), default=float)
    print("ok", out)


if __name__ == "__main__":
    main()
