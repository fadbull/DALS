#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dal_blocks.py — блоки заказов D / S по методичке SMS (гл. 1, 4).

Все блоки — одно явление («матрёшка»): место, где крупный капитал набрал
позицию со снятием ликвидности. D (demand) — для лонга, S (supply) — для шорта.

    OB       две свечи: противоположная свеча поглощена следующей (по телу,
             в идеале и по тени). Зона — от крайней тени до тела поглощённой
             свечи: тело и тень в одной зоне (Rejection Block не дробим).
    Demand / одна свеча поглощена несколькими (2–3) свечами по направлению без
    Supply   контр-свечей, перебивающих экстремумы (внутренние допустимы).
             Зона — как у OB.
    SCOB     одна свеча (цвет не важен): тенью сняла ликвидность слева,
             полностью поглощена движением, и сразу после неё — FVG.
             Зона — high–low свечи.
    Breaker  блок, который дал реакцию, а затем был ИМПУЛЬСНО пробит
             закрытием (с FVG на пробое). Меняет полярность, вход на ретесте.

Обязательное условие для OB и Demand/Supply — снятие ликвидности: экстремум
блока ниже (для D) ближайшего неснятого фрактального лоя слева. Флаг "swept"
отдаётся всегда, фильтр — в дашборде. Блок гаснет закреп-закрытием за дальней
границей (как FVG: два закрытия подряд).
"""

from __future__ import annotations

import numpy as np

from dal_structure import pivots

HOLD = 2          # закрытий подряд за границей = закреп
HOLD_ATR = 0.1    # закрытие считается «за блоком», только если ушло за край дальше 0.1 ATR:
                  # закрытие на 0.2 $ выше края — это пересвип/девиация, а не закреп (ETH 29.11, 1h D/S)


def _swept_left(c, i, side, hs, ls, look=60):
    """Сняла ли свеча i (её тень) фрактал слева, ещё не снятый до неё."""
    if side == "up":
        lows = [j for j in ls if i - look <= j < i - 1]
        for j in reversed(lows):
            lv = c[j, 3]
            if c[j + 1:i, 3].min(initial=np.inf) <= lv:      # уже сняли раньше
                continue
            if c[i, 3] < lv:
                return True
        return False
    highs = [j for j in hs if i - look <= j < i - 1]
    for j in reversed(highs):
        lv = c[j, 2]
        if c[j + 1:i, 2].max(initial=-np.inf) >= lv:
            continue
        if c[i, 2] > lv:
            return True
    return False


def _life(c, start, side, lo, hi, tol=0.0):
    """(reacted, end, impulsive_break) с бара start. tol — на сколько закрытие должно уйти за край."""
    touched = reacted = False
    run = 0
    for j in range(start, len(c)):
        h, l, cl = c[j, 2], c[j, 3], c[j, 4]
        if side == "up":
            if l <= hi:
                touched = True
            beyond, back = cl < lo - tol, cl > hi
        else:
            if h >= lo:
                touched = True
            beyond, back = cl > hi + tol, cl < lo
        run = run + 1 if beyond else 0
        if run >= HOLD:
            # импульсный пробой: на участке пробоя есть FVG против блока
            a = max(start, j - 3)
            imp = False
            for q in range(a + 1, j + 1):
                if q + 1 >= len(c) or q - 1 < 0:
                    continue
                if side == "up" and c[q - 1, 3] > c[q + 1, 2]:
                    imp = True
                if side == "down" and c[q - 1, 2] < c[q + 1, 3]:
                    imp = True
            return reacted, j, imp
        if touched and back:
            reacted = True
    return reacted, None, False


def find_blocks(c: np.ndarray, k: int = 2, max_engulf: int = 3) -> list[dict]:
    """Все блоки ряда (индексы баров). Закрытые свечи."""
    n = len(c)
    if n < 10:
        return []
    o, h, l, cl = c[:, 1], c[:, 2], c[:, 3], c[:, 4]
    hs, ls = pivots(c, k)
    out = []
    for i in range(1, n - 2):
        red, green = cl[i] < o[i], cl[i] > o[i]
        # ── OB / Demand (лонг): красная свеча i поглощена следующей / несколькими зелёными
        for side, opp in (("up", red), ("down", green)):
            if not opp:
                continue
            sgn = 1 if side == "up" else -1
            ref = o[i]                              # тело поглощённой: верх для D, низ для S
            ext = h[i] if side == "up" else l[i]    # экстремум для «полного поглощения»
            kind = None
            last = None
            for m in range(1, max_engulf + 1):
                j = i + m
                if j >= n:
                    break
                cj_dir = np.sign(cl[j] - o[j]) * sgn
                if cj_dir < 0:
                    # контр-свеча допустима только внутренняя
                    if not (h[j] <= h[j - 1] and l[j] >= l[j - 1]):
                        break
                    continue
                if (cl[j] - ref) * sgn > 0:
                    kind = "OB" if m == 1 else "DS"
                    last = j
                    break
            if kind is None:
                continue
            full = (cl[last] - ext) * sgn > 0            # перекрыт и экстремум (тень)
            lo, hi = (l[i], max(o[i], cl[i])) if side == "up" else (min(o[i], cl[i]), h[i])
            if hi <= lo:
                continue
            swept = _swept_left(c, i, side, hs, ls) or _swept_left(c, last, side, hs, ls)
            out.append({"kind": kind, "side": side, "i": i, "lo": float(lo), "hi": float(hi),
                        "swept": bool(swept), "full": bool(full), "start": last + 1})
        # ── SCOB: одна свеча, сняла ликвидность тенью, сразу за ней FVG
        if i + 2 < n:
            for side in ("up", "down"):
                fvg = l[i + 2] > h[i] if side == "up" else h[i + 2] < l[i]
                if not fvg:
                    continue
                absorbed = (cl[i + 1] > h[i]) if side == "up" else (cl[i + 1] < l[i])
                if not absorbed:
                    continue
                if not _swept_left(c, i, side, hs, ls):
                    continue
                out.append({"kind": "SCOB", "side": side, "i": i, "lo": float(l[i]), "hi": float(h[i]),
                            "swept": True, "full": True, "start": i + 2})
    # жизненный цикл + брейкеры
    from dal_fibdiv import atr
    tol = HOLD_ATR * float(np.median(atr(c)[-200:]))
    res = []
    for b in out:
        reacted, end, imp = _life(c, b["start"], b["side"], b["lo"], b["hi"], tol)
        b.update(end=end, reacted=reacted)
        res.append(b)
        if end is not None and reacted and imp:
            inv = "down" if b["side"] == "up" else "up"
            r2, e2, _ = _life(c, end + 1, inv, b["lo"], b["hi"], tol)
            res.append({"kind": "BRK", "side": inv, "i": end, "lo": b["lo"], "hi": b["hi"],
                        "swept": b["swept"], "full": True, "start": end + 1, "end": e2,
                        "reacted": r2, "src": b["kind"]})
    return res


def build_blocks(series: dict, price: float, per_side: int = 3, keep_ended: int = 4,
                 band: float = 0.12, lookback: int = 600, max_w_atr: float = 1.5) -> list[dict]:
    """Для дашборда: по ТФ живые блоки, ближайшие к цене, + немного погашенных."""
    res = []
    for tf, c in series.items():
        if len(c) < 20:
            continue
        cc = c[:-1][-lookback:]
        T = lambda i: int(cc[int(i), 0]) // 1000      # noqa: E731
        items = find_blocks(cc)
        # слишком широкие блоки (огромная свеча) — не точка входа, а шум на графике
        from dal_fibdiv import atr
        wmax = max_w_atr * float(np.median(atr(cc)[-200:]))
        items = [b for b in items if b["hi"] - b["lo"] <= wmax]
        alive = [b for b in items if b["end"] is None
                 and abs((b["lo"] + b["hi"]) / 2 / price - 1) <= band]
        # одна и та же зона из разных определений — оставляем старшее по точности
        prio = {"SCOB": 0, "OB": 1, "DS": 2, "BRK": 3}
        seen, uniq = [], []
        for b in sorted(alive, key=lambda b: (prio[b["kind"]], -b["i"])):
            if any(b["side"] == s["side"] and min(b["hi"], s["hi"]) - max(b["lo"], s["lo"]) >
                   0.8 * min(b["hi"] - b["lo"], s["hi"] - s["lo"]) for s in seen):
                continue
            seen.append(b)
            uniq.append(b)
        pick = []
        for kind in ("OB", "DS", "SCOB", "BRK"):
            ks = [b for b in uniq if b["kind"] == kind]
            up = sorted([b for b in ks if b["lo"] > price], key=lambda b: b["lo"])[:per_side]
            dn = sorted([b for b in ks if b["hi"] < price], key=lambda b: -b["hi"])[:per_side]
            inn = [b for b in ks if b["lo"] <= price <= b["hi"]]
            pick += inn + up + dn
        ended = sorted([b for b in items if b["end"] is not None], key=lambda b: b["end"])[-keep_ended:]
        for b in pick + ended:
            res.append({"kind": b["kind"], "tf": tf, "side": b["side"], "lo": b["lo"], "hi": b["hi"],
                        "swept": b["swept"], "full": b["full"], "t": T(b["i"]),
                        "t_end": None if b["end"] is None else T(b["end"])})
    return res
