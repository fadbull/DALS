#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dal_liquidity.py — ликвидность по методичкам (SMS, Структура, Уровни, KillZones).

    Фрактальная   значимый экстремум (фрактал k=2): за ним стоят стопы.
                  «!» — ликвидность не снята, «V» — снята (тенью прошли уровень),
                  со временем снятия.
    EQH / EQL     равные хаи / лои: два и более фрактала в пределах
                  tol·ATR, между которыми уровень не снимали, — «полка»
                  ликвидности, сильнейшая цель (у трейдера — красная жирная линия).
    Трендовая     «ёлочка»: серия повышающихся лоёв (ликвидность снизу) или
                  понижающихся хаёв (сверху) — линия через них. Пробой линии
                  закрытием = ликвидность снята («V»). У трейдера — «SSS»/«$$$».

Слабые хай/лой (SMS) остаются в индикаторе «Структура»; PDH/PDL/PWH/PWL —
в своём индикаторе (там же отметка их снятия).
"""

from __future__ import annotations

import numpy as np

from dal_structure import pivots
from dal_fibdiv import atr


def fractal_pools(c: np.ndarray, k: int = 2) -> list[dict]:
    """Фрактальные хаи/лои со статусом снятия."""
    hs, ls = pivots(c, k)
    n = len(c)
    out = []
    for typ, idx, col in (("H", hs, 2), ("L", ls, 3)):
        for i in idx:
            p = float(c[i, col])
            sw = None
            for j in range(i + 1, n):
                if (typ == "H" and c[j, 2] > p) or (typ == "L" and c[j, 3] < p):
                    sw = j
                    break
            out.append({"type": typ, "kind": "fractal", "i": i, "i2": i, "p": p, "swept": sw})
    return out


def equal_levels(c: np.ndarray, pools: list[dict], tol_atr: float = 0.25, min_gap: int = 3) -> list[dict]:
    """EQH/EQL — «полка ликвидности»: ≥2 фрактала одного типа почти на одном уровне
    (разница ≤ tol_atr·ATR), между которыми уровень никто не пробивал.

    Допуск 0.25 ATR подобран по полкам со скринов трейдера (BTC 27.10 5m, BTC 22.10 4h,
    ETH 07.11 1m, ETH 25.11 3m — все четыре находятся на ТФ графика; при 0.1 ATR — одна).
    members — индексы самих вершин/лоёв полки: их и соединяет линия на графике."""
    a = float(np.median(atr(c)[-200:])) if len(c) > 1 else 0
    tol = tol_atr * a
    out = []
    for typ in ("H", "L"):
        ps = sorted([p for p in pools if p["type"] == typ], key=lambda p: p["i"])
        for x, p in enumerate(ps):
            grp = [p]
            for q in ps[x + 1:]:
                if q["i"] - grp[-1]["i"] < min_gap:
                    continue
                lvl = max(g["p"] for g in grp) if typ == "H" else min(g["p"] for g in grp)
                # между ними уровень не пробивали
                seg = c[grp[0]["i"] + 1:q["i"]]
                broken = len(seg) and ((typ == "H" and seg[:, 2].max() > lvl + tol) or
                                       (typ == "L" and seg[:, 3].min() < lvl - tol))
                if broken:
                    break
                if abs(q["p"] - p["p"]) <= tol:
                    grp.append(q)
            if len(grp) < 2:
                continue
            lvl = max(g["p"] for g in grp) if typ == "H" else min(g["p"] for g in grp)
            last = grp[-1]["i"]
            sw = None
            for j in range(last + 1, len(c)):
                if (typ == "H" and c[j, 2] > lvl) or (typ == "L" and c[j, 3] < lvl):
                    sw = j
                    break
            out.append({"type": typ, "kind": "EQ", "i": grp[0]["i"], "i2": last, "p": float(lvl),
                        "n": len(grp), "swept": sw, "members": [(g["i"], g["p"]) for g in grp]})
    # одна полка — одна запись (самая длинная)
    out.sort(key=lambda e: (-e["n"], e["i"]))
    uniq = []
    for e in out:
        if any(e["type"] == u["type"] and u["i"] <= e["i"] and e["i2"] <= u["i2"] and abs(e["p"] - u["p"]) <= tol
               for u in uniq):
            continue
        uniq.append(e)
    return uniq


def trend_liquidity(c: np.ndarray, k: int = 2, min_pts: int = 3) -> list[dict]:
    """
    Трендовая ликвидность: последняя серия ≥ min_pts повышающихся лоёв
    (линия снизу) и понижающихся хаёв (линия сверху). Линия — через первую
    и последнюю точку серии; пробой — первое закрытие за линией после неё.
    """
    hs, ls = pivots(c, k)
    out = []
    for side, idx, col in (("below", ls, 3), ("above", hs, 2)):
        if len(idx) < min_pts:
            continue
        run = [idx[-1]]
        for j in reversed(idx[:-1]):
            better = c[run[0], col] > c[j, col] if side == "below" else c[run[0], col] < c[j, col]
            if not better:
                break
            run.insert(0, j)
        if len(run) < min_pts:
            continue
        a, b = run[0], run[-1]
        pa, pb = float(c[a, col]), float(c[b, col])
        slope = (pb - pa) / (b - a)
        line = lambda q: pa + slope * (q - a)              # noqa: E731
        brk = None
        for q in range(b + 1, len(c)):
            if (side == "below" and c[q, 4] < line(q)) or (side == "above" and c[q, 4] > line(q)):
                brk = q
                break
        end = brk if brk is not None else len(c) - 1
        out.append({"side": side, "i0": a, "p0": pa, "i1": b, "p1": pb, "touches": len(run),
                    "break": brk, "i_end": end, "p_end": float(line(end))})
    return out


def build_liquidity(c: np.ndarray, k: int = 2, keep: int = 400) -> dict:
    """Ликвидность одного ТФ для дашборда (время — в секундах)."""
    if len(c) < 30:
        return {}
    c = c[:-1][-keep:]
    T = lambda i: int(c[int(i), 0]) // 1000            # noqa: E731
    pools = fractal_pools(c, k)
    eq = equal_levels(c, pools)
    tl = trend_liquidity(c, k)
    price = float(c[-1, 4])

    def P(x):
        d = {"type": x["type"], "kind": x["kind"], "p": x["p"], "t": T(x["i"]), "t2": T(x["i2"]),
             "n": x.get("n", 1), "t_swept": None if x["swept"] is None else T(x["swept"])}
        if "members" in x:
            d["members"] = [{"t": T(i), "p": p} for i, p in x["members"]]
        return d
    return {
        "price": price,
        "pools": [P(x) for x in pools],
        "eq": [P(x) for x in eq],
        "trend": [{"side": t["side"], "t0": T(t["i0"]), "p0": t["p0"], "t1": T(t["i1"]), "p1": t["p1"],
                   "touches": t["touches"], "t_break": None if t["break"] is None else T(t["break"]),
                   "t_end": T(t["i_end"]), "p_end": t["p_end"]} for t in tl],
    }
