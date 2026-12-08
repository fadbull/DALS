#!/usr/bin/env python3
"""Синтетика: блоки D/S и ликвидность. Запуск: python3 tests/test_blocks_liq.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dal_blocks import find_blocks  # noqa: E402
from dal_liquidity import fractal_pools, equal_levels, trend_liquidity  # noqa: E402


def bars(rows):
    return np.array([[i * 60_000, *r, 1.0] for i, r in enumerate(rows)], float)


# лой-фрактал 100 в баре 2, потом подъём и возврат
BASE = [(103, 104, 102, 102.5), (102.5, 103, 101, 101.2), (101.2, 101.5, 100, 100.8),
        (100.8, 102.5, 100.6, 102.2), (102.2, 103.5, 102, 103.2), (103.2, 103.6, 102.4, 102.6),
        (102.6, 102.8, 101.6, 101.8)]


def test_ob_with_sweep():
    rows = BASE + [(101.8, 102, 99.5, 100.2),     # красная, тенью сняла лой 100
                   (100.2, 103, 100.1, 102.8),     # зелёная поглотила (close > open красной 101.8)
                   (102.8, 104, 102.6, 103.8), (103.8, 104.5, 103.5, 104.2)]
    obs = [b for b in find_blocks(bars(rows)) if b["kind"] == "OB" and b["side"] == "up" and b["i"] == 7]
    assert obs, "OB не найден"
    b = obs[0]
    assert b["swept"] and abs(b["lo"] - 99.5) < 1e-9 and abs(b["hi"] - 101.8) < 1e-9, b


def test_ob_without_sweep_flagged():
    rows = BASE + [(101.8, 102, 100.9, 101.0), (101.0, 103, 100.95, 102.8),
                   (102.8, 104, 102.6, 103.8), (103.8, 104.5, 103.5, 104.2)]
    obs = [b for b in find_blocks(bars(rows)) if b["kind"] == "OB" and b["side"] == "up" and b["i"] == 7]
    assert obs and not obs[0]["swept"], obs


def test_demand_multi_candle():
    rows = BASE + [(101.8, 102, 99.5, 100.2),     # красная
                   (100.2, 101.2, 100.1, 101.0),   # зелёная, ещё не выше 101.8
                   (101.0, 102.6, 100.9, 102.4),   # вторая зелёная — поглощение
                   (102.4, 103.5, 102.2, 103.3), (103.3, 104, 103.1, 103.9)]
    ds = [b for b in find_blocks(bars(rows)) if b["kind"] == "DS" and b["i"] == 7]
    assert ds and ds[0]["swept"], [b for b in find_blocks(bars(rows)) if b["i"] == 7]


def test_scob():
    rows = BASE + [(101.8, 102.1, 99.6, 101.9),    # SCOB: тенью сняла 100
                   (101.9, 103.5, 101.8, 103.3),   # закрылась выше хая SCOB (102.1)
                   (103.3, 104.5, 102.6, 104.2),   # лой 102.6 > хай SCOB 102.1 → FVG
                   (104.2, 105, 104, 104.8)]
    sc = [b for b in find_blocks(bars(rows)) if b["kind"] == "SCOB" and b["i"] == 7]
    assert sc and sc[0]["side"] == "up" and abs(sc[0]["lo"] - 99.6) < 1e-9, sc


def test_breaker():
    rows = BASE + [(101.8, 102, 99.5, 100.2), (100.2, 103, 100.1, 102.8),   # OB D 99.5–101.8
                   (102.8, 104, 102.6, 103.8),
                   (103.8, 104, 101.5, 102.5),     # тест зоны и закрытие выше — реакция
                   (102.5, 102.6, 99.8, 100.0),    # импульс вниз
                   (100.0, 100.1, 97.0, 97.2),     # закреп ниже 99.5, FVG
                   (97.2, 97.5, 96.0, 96.5), (96.5, 98, 96.2, 97.8)]
    bl = find_blocks(bars(rows))
    ob = [b for b in bl if b["kind"] == "OB" and b["i"] == 7]
    assert ob and ob[0]["end"] is not None and ob[0]["reacted"], ob
    brk = [b for b in bl if b["kind"] == "BRK" and b["side"] == "down"]
    assert brk, "брейкер не найден"


def test_fractal_swept_and_eq():
    rows = [(100, 101, 99, 100.5), (100.5, 102, 100, 101.8), (101.8, 105, 101.5, 102),   # хай 105
            (102, 103, 101, 101.5), (101.5, 102, 100, 100.5), (100.5, 104.95, 100.4, 102),  # хай 104.95
            (102, 103, 101.2, 101.6), (101.6, 102, 100.8, 101), (101, 106, 100.9, 105.5)]  # снятие
    c = bars(rows)
    pools = fractal_pools(c, 2)
    h = [p for p in pools if p["type"] == "H" and p["i"] == 2]
    assert h and h[0]["swept"] == 8, h
    eq = equal_levels(c, pools, tol_atr=0.2)
    assert eq and eq[0]["type"] == "H" and eq[0]["n"] == 2 and eq[0]["swept"] == 8, eq


def test_trend_liquidity_break():
    # «ёлочка»: повышающиеся лои 100, 101, 102, затем пробой линии вниз
    rows = []
    for base in (100, 101, 102):
        rows += [(base + 2, base + 2.5, base + 1.5, base + 1.6), (base + 1.6, base + 1.8, base + .6, base + .7),
                 (base + .7, base + .9, base, base + .5), (base + .5, base + 2, base + .4, base + 1.9),
                 (base + 1.9, base + 3, base + 1.8, base + 2.8)]
    rows += [(104.8, 105, 103.5, 103.6), (103.6, 103.7, 100.5, 100.8)]   # закрытие под линией
    tl = trend_liquidity(bars(rows), k=2)
    below = [t for t in tl if t["side"] == "below"]
    assert below and below[0]["touches"] >= 3 and below[0]["break"] is not None, tl


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn(); print("ok  ", name)
            except Exception as e:                       # noqa: BLE001
                fails += 1; print("FAIL", name, type(e).__name__, e)
    sys.exit(1 if fails else 0)
