#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dal_fvg.py — имбалансы по методичке SMS (гл. 2–3) и «Входы МТФ» (6.2).

    FVG   три свечи, тени 1-й и 3-й не соприкасаются. Работает, пока цена
          не ЗАКРЕПИТСЯ телом за дальней границей: прокол тенью не гасит
          (методичка МТФ, 6.2). Многократные касания зону не ослабляют.
    IFVG  FVG пробит закрытием до того, как дал реакцию, — меняет
          полярность (поддержка ↔ сопротивление). Если сначала была
          реакция (цена зашла и закрылась обратно за ближней границей),
          это просто отработанный имбаланс, не инверсия.
    BPR   пересечение пробитого FVG и встречного FVG, который его пробил.
          Сторона — по новому FVG; гаснет так же, закрытием за границей.
"""

from __future__ import annotations

import numpy as np


# Сколько закрытий подряд за дальней границей считается «закрепом».
# 1 — гасит первое же закрытие; 2 — закрытие + следующая свеча удержалась
# (методичка SMS, 2.2: «импульсная свеча закрывается за уровнем, а следующая
# удерживает цену»). Сверка со скринами трейдера: см. ALGORITHM.md.
HOLD = 2


def _life(c: np.ndarray, start: int, side: str, lo: float, hi: float, hold: int | None = None):
    """С бара start: (touched, reacted, end_index | None). end — бар закрепа."""
    hold = HOLD if hold is None else hold
    touched = reacted = False
    run = 0
    for j in range(start, len(c)):
        h, l, cl = c[j, 2], c[j, 3], c[j, 4]
        if side == "up":
            if l <= hi:
                touched = True
            beyond, back = cl < lo, cl > hi
        else:
            if h >= lo:
                touched = True
            beyond, back = cl > hi, cl < lo
        run = run + 1 if beyond else 0
        if run >= hold:
            return touched, reacted, j
        if touched and back:
            reacted = True
    return touched, reacted, None


def find_fvgs(c: np.ndarray, min_rel: float = 0.0004) -> list[dict]:
    """Все FVG / IFVG / BPR ряда с жизненным циклом (индексы баров)."""
    out = []
    n = len(c)
    raw = []
    for i in range(1, n - 1):
        a, b = c[i - 1], c[i + 1]
        if a[2] < b[3]:
            lo, hi, side = a[2], b[3], "up"
        elif a[3] > b[2]:
            lo, hi, side = b[2], a[3], "down"
        else:
            continue
        if (hi - lo) / lo < min_rel:
            continue
        touched, reacted, end = _life(c, i + 2, side, lo, hi)
        g = {"kind": "FVG", "i": i, "side": side, "lo": float(lo), "hi": float(hi),
             "end": end, "touched": touched, "reacted": reacted}
        raw.append(g)
        out.append(g)
        if end is not None and not reacted:
            inv = "down" if side == "up" else "up"
            t2, r2, e2 = _life(c, end + 1, inv, lo, hi)
            out.append({"kind": "IFVG", "i": end, "side": inv, "lo": float(lo), "hi": float(hi),
                        "end": e2, "touched": t2, "reacted": r2, "src": i})
    # BPR: пробитый FVG + встречный FVG, родившийся на этом же пробое
    by_mid = {}
    for g in raw:
        by_mid.setdefault(g["i"], []).append(g)
    for a in raw:
        if a["end"] is None or a["reacted"]:
            continue
        for m in range(a["end"] - 2, a["end"] + 2):
            for b in by_mid.get(m, []):
                if b["side"] == a["side"] or b["i"] <= a["i"]:
                    continue
                lo, hi = max(a["lo"], b["lo"]), min(a["hi"], b["hi"])
                if hi <= lo:
                    continue
                t2, r2, e2 = _life(c, b["i"] + 2, b["side"], lo, hi)
                out.append({"kind": "BPR", "i": b["i"], "side": b["side"], "lo": float(lo),
                            "hi": float(hi), "end": e2, "touched": t2, "reacted": r2})
    return out


def build_fvgs(series: dict, last_price: float, keep_active: int = 4,
               keep_ended: int = 6, band: float = 0.15, lookback: int = 600) -> list[dict]:
    """
    Для дашборда: по каждому ТФ живые зоны (до keep_active каждого вида)
    и несколько недавно погашенных — их рисуем обрезанными и бледными.
    series: {"5m": c5, "15m": c15, ...}
    """
    res = []
    for tf, c in series.items():
        if len(c) < 10:
            continue
        cc = c[:-1][-lookback:]                     # только закрытые свечи
        T = lambda i: int(cc[int(i), 0]) // 1000    # noqa: E731
        items = find_fvgs(cc)
        for kind in ("FVG", "IFVG", "BPR"):
            act = [g for g in items if g["kind"] == kind and g["end"] is None]
            ended = [g for g in items if g["kind"] == kind and g["end"] is not None]
            act = [g for g in act if abs((g["lo"] + g["hi"]) / 2 / last_price - 1) <= band]
            # ближайшие к цене: дальние на экране всё равно не видны, а график засоряют
            dist = lambda g: 0.0 if g["lo"] <= last_price <= g["hi"] else \
                min(abs(g["lo"] - last_price), abs(g["hi"] - last_price))      # noqa: E731
            lim = keep_active if kind == "FVG" else max(1, keep_active // 2)
            act = sorted(sorted(act, key=dist)[:lim], key=lambda g: g["i"])
            ended.sort(key=lambda g: g["end"])
            for g in act + ended[-keep_ended:]:
                res.append({"kind": kind, "tf": tf, "side": g["side"], "lo": g["lo"], "hi": g["hi"],
                            "t": T(g["i"]), "t_end": None if g["end"] is None else T(g["end"]),
                            "touched": g["touched"]})
    return res
