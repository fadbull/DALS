#!/usr/bin/env python3
"""Синтетика для зон интереса. Запуск: python3 tests/test_poi.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dal_poi import find_poi, nearest, build_poi  # noqa: E402


def saw():
    """Цена ходит 100↔110 и шесть раз отказывается от 110 тенями (и сверху, и снизу)."""
    rows, t = [], 0
    def leg(a, b, n, wick_up=0.0, wick_dn=0.0):
        nonlocal t
        for x in np.linspace(a, b, n):
            o, c = x - 0.2 * np.sign(b - a), x
            rows.append([t * 3_600_000, o, max(o, c) + 0.3 + wick_up, min(o, c) - 0.3 - wick_dn, c, 1])
            t += 1
    for i in range(3):
        leg(100, 108.5, 8); rows[-1][2] = 110.3      # тень в 110, тело ниже
        leg(108.5, 100, 8)
    leg(100, 114, 10)                                  # пробой вверх
    for i in range(3):
        leg(114, 111.5, 6); rows[-1][3] = 109.8       # сверху: тень в 110, тело выше
        leg(111.5, 114, 6)
    return np.array(rows, float)


def test_zone_at_rejections():
    c = saw()
    zs = find_poi(c, k=2, w_atr=0.8, min_touch=4, mode="wick")
    assert zs, "зона не найдена"
    best = max(zs, key=lambda z: z["touches"])
    assert best["lo"] <= 110.3 and best["hi"] >= 109.8, best
    assert best["highs"] >= 1 and best["lows"] >= 1, best


def test_nearest():
    zs = [{"lo": 90, "hi": 91}, {"lo": 95, "hi": 96}, {"lo": 104, "hi": 105},
          {"lo": 110, "hi": 111}, {"lo": 99, "hi": 101}]
    got = nearest(zs, 100, 1, 1)
    assert [z["lo"] for z in got] == [99, 104, 95], got


def test_build_poi_smoke():
    c = saw()
    out = build_poi({"4h": c, "1h": c}, float(c[-1, 4]))
    assert out and {"tf", "lo", "hi", "touches", "t"} <= set(out[0]), out


def htf_series():
    """Дневки: цена 6 раз сильно разворачивается от 100 (и сверху, и снизу), потом уходит."""
    rows, t = [], 0
    def day(o, c, hi=None, lo=None):
        nonlocal t
        rows.append([t * 86_400_000, o, hi if hi else max(o, c) + 0.5, lo if lo else min(o, c) - 0.5, c, 1]); t += 1
    for i in range(60):                       # фон: шум около 120
        day(120 + (i % 3), 121 + (i % 2))
    for i in range(6):
        for x in (112, 106, 101):             # спуск к 100 и сильный отскок
            day(x + 1, x)
        day(101, 100.5, lo=99.6)              # разворот от 100
        for x in (106, 112, 118):
            day(x - 1, x)
    for i in range(80):
        day(125 + (i % 4), 126 + (i % 3))
    return np.array(rows, float)


def test_htf_zone_repeated_reactions():
    from dal_poi import find_poi_htf
    zs = find_poi_htf(htf_series(), k=2, w_atr=1.5, min_touch=3, move_atr=1.5)
    assert zs, "старшая зона не найдена"
    z = min(zs, key=lambda z: abs((z["lo"] + z["hi"]) / 2 - 100))
    assert z["lo"] <= 100.2 and z["touches"] >= 3, z


def test_htf_ignores_weak_reactions():
    from dal_poi import find_poi_htf
    rng = np.random.default_rng(1)
    n = 300
    base = 100 + np.cumsum(rng.normal(0, 0.05, n))
    c = np.column_stack([np.arange(n) * 86_400_000, base, base + 0.4, base - 0.4, base, np.ones(n)])
    c[1:, 1] = c[:-1, 4]
    assert not find_poi_htf(c, k=2, w_atr=1.5, min_touch=3, move_atr=3.0), "слабые развороты не зоны"


def test_build_poi_1d_1w_flags():
    c = htf_series()
    w = c[::7].copy()
    w[:, 0] = np.arange(len(w)) * 7 * 86_400_000
    out = build_poi({"1W": w, "1D": c}, float(c[-1, 4]))
    d = [z for z in out if z["tf"] == "1D"]
    assert d and "weekly" in d[0], out
    assert all(z["tf"] in ("1W", "1D") for z in out)


def test_v2_zone_by_bodies_and_predicted_wick():
    """Зона v2 — по телам свечей вершин; одиночная экстремумная вершина — с тенью."""
    from dal_poi import find_poi_v2
    rows, t = [], 0
    def bar(o, c, hi=None, lo=None):
        nonlocal t
        rows.append([t * 86_400_000, o, hi if hi is not None else max(o, c) + .3,
                     lo if lo is not None else min(o, c) - .3, c, 1]); t += 1
    for x in range(20):                      # фон
        bar(150 + (x % 2), 150.5 - (x % 2) * .5)
    for x in (148, 144, 140, 136, 132):      # падение — 5 красных
        bar(x + 4, x)
    bar(132, 130, lo=126)                    # разворотная: тело 130–132, тень до 126 (новый минимум)
    for x in (133, 137, 141, 145, 149):      # сильный откуп — 5 зелёных
        bar(x - 3, x)
    for x in (147, 145, 143):
        bar(x + 2, x)
    c = np.array(rows, float)
    zs = find_poi_v2(c, move_atr=1.0, max_w_atr=3.0)
    z = min(zs, key=lambda z: z["lo"])
    assert z["kind"] == "предполагаемая" and z["extreme"], z
    assert abs(z["lo"] - 126) < 1e-9, z      # тень включена (экстремумная)
    assert z["hi"] <= 134, z                 # верх — по телу, не по тени


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn(); print("ok  ", name)
            except Exception as e:                       # noqa: BLE001
                fails += 1; print("FAIL", name, type(e).__name__, e)
    sys.exit(1 if fails else 0)
