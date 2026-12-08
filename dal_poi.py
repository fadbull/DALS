#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dal_poi.py — зоны интереса («жёлтые прямоугольники» трейдера).

Это не ордер-блоки. Определение трейдера и методичек (BTC-анализ, KillZones):
  • зона — диапазон, куда цена исторически доставлялась не раз и
    разворачивалась сразу или после проторговки; из неё шли импульсы в
    разные стороны;
  • у зоны обязательно есть экстремумы, и ТЕЛО свечи экстремума полностью
    лежит внутри зоны (тени разворотов могут выходить за неё);
  • касания с обеих сторон: зона была и поддержкой, и сопротивлением;
  • ширина — по свечным границам, а не фиксированным процентом;
  • зона актуальна, пока цена её «видит» и реагирует; на графике — только
    ближайшие выше и ниже цены.

Алгоритм:
  1. Свинги ТФ (фрактал k): у каждого берём тело свечи экстремума.
  2. Ищем полосы, в которые целиком входят тела ≥ min_touch свингов,
     разнесённых во времени; ширина полосы ≤ w_atr × ATR(14) ТФ.
     Границы полосы — крайние границы этих тел.
  3. Оценка: число разворотов, есть ли развороты сверху (хаи) и снизу
     (лои), свежесть последнего касания.
  4. Жадно берём лучшие непересекающиеся полосы; затем на экран — ближайшие
     к цене сверху и снизу.
"""

from __future__ import annotations

import numpy as np

from dal_structure import pivots
from dal_fibdiv import atr


def _bodies(c, idx):
    o, cl = c[idx, 1], c[idx, 4]
    return np.minimum(o, cl), np.maximum(o, cl)


def find_poi(c: np.ndarray, k: int = 2, w_atr: float = 1.0, min_touch: int = 3,
             both_sides: bool = True, min_gap: int = 3, lookback: int | None = None,
             max_zones: int = 30, mode: str = "body",
             min_sep: float = 0.0) -> list[dict]:
    """Зоны интереса ряда c (закрытые свечи). Возвращает список по убыванию силы."""
    src = c if lookback is None else c[-lookback:]
    n = len(src)
    if n < 4 * k + 10:
        return []
    if mode == "bedge":
        # фракталы по ТЕЛАМ: хай свинга — максимум max(o,c), лой — минимум min(o,c)
        bt = np.maximum(src[:, 1], src[:, 4])
        bb = np.minimum(src[:, 1], src[:, 4])
        tmp = src.copy()
        tmp[:, 2], tmp[:, 3] = bt, bb
        hs, ls = pivots(tmp, k)
    else:
        hs, ls = pivots(src, k)
    piv = sorted([(i, "H") for i in hs] + [(i, "L") for i in ls])
    if len(piv) < min_touch:
        return []
    idx = np.array([p[0] for p in piv])
    typ = np.array([p[1] for p in piv])
    blo, bhi = _bodies(src, idx)
    if mode == "wick":            # точка разворота — кончик тени
        ext = np.where(typ == "H", src[idx, 2], src[idx, 3])
        blo, bhi = ext.copy(), ext.copy()
    elif mode == "bedge":         # точка разворота — край тела экстремальной свечи
        ext = np.where(typ == "H", np.maximum(src[idx, 1], src[idx, 4]),
                       np.minimum(src[idx, 1], src[idx, 4]))
        blo, bhi = ext.copy(), ext.copy()
    elif mode == "rej":           # полоса отказа: от тела до кончика тени
        blo = np.where(typ == "H", bhi, src[idx, 3])
        bhi2 = np.where(typ == "H", src[idx, 2], _bodies(src, idx)[0])
        bhi = bhi2
    a = atr(src)
    wmax = w_atr * float(np.median(a[-200:]))

    order = np.argsort((blo + bhi) / 2)
    cand = []
    m = len(order)
    for s in range(m):
        lo, hi = blo[order[s]], bhi[order[s]]
        mem = [order[s]]
        for e in range(s + 1, m):
            j = order[e]
            nlo, nhi = min(lo, blo[j]), max(hi, bhi[j])
            if nhi - nlo > wmax:
                if blo[j] > lo + wmax:
                    break
                continue
            lo, hi = nlo, nhi
            mem.append(j)
        # касания должны быть разными разворотами, а не соседними свечами
        times = sorted(idx[mem])
        distinct = 1 + sum(1 for x, y in zip(times, times[1:]) if y - x >= min_gap)
        kinds = set(typ[mem])
        if distinct < min_touch or (both_sides and len(kinds) < 2):
            continue
        last = int(max(idx[mem]))
        score = distinct + 0.5 * (len(kinds) == 2) + 1.5 * last / n
        cand.append({"lo": float(lo), "hi": float(hi), "touches": distinct,
                     "highs": int(sum(typ[mem] == "H")), "lows": int(sum(typ[mem] == "L")),
                     "first": int(min(idx[mem])), "last": last, "score": score})
    cand.sort(key=lambda z: -z["score"])
    out = []
    sep = min_sep * float(np.median(a[-200:]))
    for z in cand:
        # зоны не слипаются: между соседними — хотя бы min_sep·ATR
        if any(z["lo"] < y["hi"] + sep and y["lo"] - sep < z["hi"] for y in out):
            continue
        out.append(z)
        if len(out) >= max_zones:
            break
    off = len(c) - n
    for z in out:
        z["t_first"] = int(c[z["first"] + off, 0]) // 1000
        z["t_last"] = int(c[z["last"] + off, 0]) // 1000
    return out


def nearest(zones: list[dict], price: float, above: int = 2, below: int = 2) -> list[dict]:
    """Ближайшие к цене зоны сверху и снизу (зона, в которой цена, — тоже)."""
    inside = [z for z in zones if z["lo"] <= price <= z["hi"]]
    up = sorted([z for z in zones if z["lo"] > price], key=lambda z: z["lo"])[:above]
    dn = sorted([z for z in zones if z["hi"] < price], key=lambda z: -z["hi"])[:below]
    return inside + up + dn


def find_poi_kde(c: np.ndarray, k: int = 2, bw_atr: float = 0.25, cut: float = 0.5,
                 min_touch: int = 3, both_sides: bool = True, min_gap: int = 3,
                 wick_w: float = 0.0, max_w_atr: float = 2.0, max_zones: int = 30,
                 decay: float | None = None) -> list[dict]:
    """
    Вариант через плотность: точки разворота (края тел свечей-экстремумов,
    опционально кончики теней с весом wick_w) размываются ядром шириной
    bw_atr·ATR; зона — область вокруг пика плотности, где она ≥ cut·пик.
    Ширина получается естественной: плотное скопление разворотов — узкая
    зона, растянутая проторговка — широкая.
    """
    n = len(c)
    if n < 4 * k + 10:
        return []
    bt = np.maximum(c[:, 1], c[:, 4])
    bb = np.minimum(c[:, 1], c[:, 4])
    tmp = c.copy()
    tmp[:, 2], tmp[:, 3] = bt, bb
    hs, ls = pivots(tmp, k)
    pts = [(i, "H", bt[i], 1.0) for i in hs] + [(i, "L", bb[i], 1.0) for i in ls]
    if wick_w > 0:
        wh, wl = pivots(c, k)
        pts += [(i, "H", c[i, 2], wick_w) for i in wh] + [(i, "L", c[i, 3], wick_w) for i in wl]
    if len(pts) < min_touch:
        return []
    a = float(np.median(atr(c)[-200:]))
    bw = bw_atr * a
    P = np.array([p[2] for p in pts])
    W = np.array([p[3] for p in pts])
    if decay:                                   # свежие развороты весомее
        I = np.array([p[0] for p in pts])
        W = W * np.exp(-(n - 1 - I) / decay)
    lo, hi = P.min() - 3 * bw, P.max() + 3 * bw
    step = bw / 6
    grid = np.arange(lo, hi, step)
    dens = np.zeros_like(grid)
    for p, w in zip(P, W):
        m = np.abs(grid - p) < 3 * bw
        dens[m] += w * np.exp(-0.5 * ((grid[m] - p) / bw) ** 2)
    out = []
    used = np.zeros(len(grid), bool)
    peaks = [i for i in range(1, len(grid) - 1) if dens[i] >= dens[i - 1] and dens[i] > dens[i + 1]]
    peaks.sort(key=lambda i: -dens[i])
    for pk in peaks:
        if used[pk]:
            continue
        thr = dens[pk] * cut
        l = pk
        while l > 0 and dens[l - 1] >= thr and not used[l - 1]:
            l -= 1
        r = pk
        while r < len(grid) - 1 and dens[r + 1] >= thr and not used[r + 1]:
            r += 1
        zlo, zhi = grid[l], grid[r]
        if zhi - zlo > max_w_atr * a:
            mid = grid[pk]
            zlo, zhi = max(zlo, mid - max_w_atr * a / 2), min(zhi, mid + max_w_atr * a / 2)
        used[l:r + 1] = True
        mem = [p for p in pts if zlo <= p[2] <= zhi]
        times = sorted(p[0] for p in mem)
        distinct = 1 + sum(1 for x, y in zip(times, times[1:]) if y - x >= min_gap) if times else 0
        kinds = {p[1] for p in mem}
        if distinct < min_touch or (both_sides and len(kinds) < 2):
            continue
        # границы — по крайним телам внутри (свечные границы, не сетка плотности)
        body_pts = [p[2] for p in mem if p[3] == 1.0] or [zlo, zhi]
        z = {"lo": float(min(body_pts)), "hi": float(max(body_pts)), "touches": distinct,
             "highs": sum(p[1] == "H" for p in mem), "lows": sum(p[1] == "L" for p in mem),
             "first": int(times[0]), "last": int(times[-1]), "score": float(dens[pk])}
        if z["hi"] - z["lo"] < 0.1 * a:          # одна точка — расширяем до ширины ядра
            m0 = (z["hi"] + z["lo"]) / 2
            z["lo"], z["hi"] = m0 - bw / 2, m0 + bw / 2
        out.append(z)
        if len(out) >= max_zones:
            break
    for z in out:
        z["t_first"] = int(c[z["first"], 0]) // 1000
        z["t_last"] = int(c[z["last"], 0]) // 1000
    return out


def find_poi_tight(c: np.ndarray, k: int = 3, w_atr: float = 1.5, min_touch: int = 3,
                   lam: float = 1.0, both_sides: bool = True, min_gap: int = 3,
                   max_zones: int = 30, recency: float = 1.5) -> list[dict]:
    """
    Скопления разворотов по краям тел (фракталы по телам), где выгоднее
    ПЛОТНОЕ скопление: score = касания − lam·ширина/ATR + свежесть.
    Перебираются все окна точек (по цене) шириной ≤ w_atr·ATR,
    затем жадно берутся лучшие непересекающиеся.
    """
    n = len(c)
    if n < 4 * k + 10:
        return []
    bt = np.maximum(c[:, 1], c[:, 4])
    bb = np.minimum(c[:, 1], c[:, 4])
    tmp = c.copy()
    tmp[:, 2], tmp[:, 3] = bt, bb
    hs, ls = pivots(tmp, k)
    pts = sorted([(bt[i], i, "H") for i in hs] + [(bb[i], i, "L") for i in ls])
    m = len(pts)
    if m < min_touch:
        return []
    a = float(np.median(atr(c)[-200:]))
    wmax = w_atr * a
    cand = []
    for s in range(m):
        for e in range(s + min_touch - 1, m):
            w = pts[e][0] - pts[s][0]
            if w > wmax:
                break
            mem = pts[s:e + 1]
            times = sorted(p[1] for p in mem)
            distinct = 1 + sum(1 for x, y in zip(times, times[1:]) if y - x >= min_gap)
            kinds = {p[2] for p in mem}
            if distinct < min_touch or (both_sides and len(kinds) < 2):
                continue
            last = times[-1]
            score = distinct - lam * w / a + recency * last / n
            cand.append((score, pts[s][0], pts[e][0], distinct, times[0], last,
                         sum(p[2] == "H" for p in mem), sum(p[2] == "L" for p in mem)))
    cand.sort(key=lambda x: -x[0])
    out = []
    for sc, lo, hi, d, f, l, nh, nl in cand:
        if any(lo <= z["hi"] and z["lo"] <= hi for z in out):
            continue
        if hi - lo < 0.15 * a:
            mid = (lo + hi) / 2
            lo, hi = mid - 0.075 * a, mid + 0.075 * a
        out.append({"lo": float(lo), "hi": float(hi), "touches": d, "highs": nh, "lows": nl,
                    "first": f, "last": l, "score": float(sc),
                    "t_first": int(c[f, 0]) // 1000, "t_last": int(c[l, 0]) // 1000})
        if len(out) >= max_zones:
            break
    return out


def find_poi_touch(c: np.ndarray, w_atr: float = 0.8, min_touch: int = 4, min_gap: int = 3,
                   lam: float = 1.0, bins_per_atr: int = 20, max_zones: int = 30,
                   recency: float = 1.0) -> list[dict]:
    """
    Зона = полоса, от которой цена многократно ОТКАЗЫВАЛАСЬ с обеих сторон
    (сверка 15.10 BTC 4h: верхняя зона 86 673–87 121 — это восемь хаёв-теней
    86 674…86 986 при телах ниже; нижние — проторговка телами + тени лоёв).
    Касание-отказ: тень зашла в полосу, а закрытие осталось по свою сторону.
    Касание-проторговка: тело свечи целиком внутри полосы.
    """
    n = len(c)
    if n < 30:
        return []
    a = float(np.median(atr(c)[-200:]))
    step = a / bins_per_atr
    lo0 = c[:, 3].min()
    nb = int((c[:, 2].max() - lo0) / step) + 2
    o, h, l, cl = c[:, 1], c[:, 2], c[:, 3], c[:, 4]
    bt, bb = np.maximum(o, cl), np.minimum(o, cl)
    # для каждой свечи: в какой корзине кончик тени / границы тела
    bh = ((h - lo0) / step).astype(int)
    bl = ((l - lo0) / step).astype(int)
    btop = ((bt - lo0) / step).astype(int)
    bbot = ((bb - lo0) / step).astype(int)
    wmax = max(2, int(w_atr * bins_per_atr))
    cand = []
    for s in range(nb):
        for w in range(1, wmax + 1):
            e = s + w                      # полоса [s, e)
            # отказ сверху (сопротивление): хай в полосе, тело ниже полосы
            rh = np.nonzero((bh >= s) & (bh < e) & (btop < s + w // 2 + 1))[0]
            # отказ снизу (поддержка): лой в полосе, тело выше
            rl = np.nonzero((bl >= s) & (bl < e) & (bbot >= s + w // 2))[0]
            if len(rh) + len(rl) < min_touch or not len(rh) or not len(rl):
                continue
            ev = np.sort(np.concatenate([rh, rl]))
            distinct = 1 + int(np.sum(np.diff(ev) >= min_gap))
            if distinct < min_touch:
                continue
            last = int(ev[-1])
            score = distinct - lam * w / bins_per_atr * 4 + recency * 4 * last / n
            cand.append((score, s, e, distinct, int(ev[0]), last, len(rh), len(rl)))
    cand.sort(key=lambda x: -x[0])
    out = []
    for sc, s, e, d, f, la, nh, nl in cand:
        zlo, zhi = lo0 + s * step, lo0 + e * step
        if any(zlo < z["hi"] and z["lo"] < zhi for z in out):
            continue
        out.append({"lo": float(zlo), "hi": float(zhi), "touches": d, "highs": nh, "lows": nl,
                    "first": f, "last": la, "score": float(sc),
                    "t_first": int(c[f, 0]) // 1000, "t_last": int(c[la, 0]) // 1000})
        if len(out) >= max_zones:
            break
    return out


# ─────────────────────────── для дашборда ───────────────────────────
# Параметры подобраны сверкой с 90 жёлтыми зонами трейдера (tests/check_poi.py).
# Обогащение признаков (зоны трейдера против сдвинутых полос той же ширины):
# отказы тенями в 1.2–1.4 раза чаще фона, тела/закрытия — на уровне фона.
# Поэтому 4h-зоны строятся по кончикам теней разворотных свечей.
POI_SETS = {
    "4h": dict(k=2, w_atr=0.6, min_touch=4, mode="wick"),    # recall 0.56
    "1h": dict(k=3, w_atr=1.5, min_touch=4, mode="bedge"),   # recall 0.60
}
# Старшие зоны (методичка «BTC-анализ»): подобраны по картинке урока 06.08.2026,
# где трейдер из недельных линий 80 192 / 66 649 / 53 457 сделал на 1D три
# прямоугольника (80.2–84.5k, 64.6–66.7k, 52.3–55.8k); все три находятся с IoU ≥ 0.5.
HTF_SETS = {
    "1W": dict(k=2, w_atr=0.5, min_touch=2, move_atr=1.0, bounds="tips"),
    "1D": dict(k=2, w_atr=1.5, min_touch=3, move_atr=1.5, bounds="tips"),
    # метка «1W» на дневной зоне: в неё попал недельный ориентир с ≥3 сильными разворотами
    "1Wmark": dict(k=2, w_atr=0.3, min_touch=3, move_atr=1.0, bounds="tips"),
}


def _pack(tf, z, **extra):
    d = {"tf": tf, "lo": z["lo"], "hi": z["hi"], "touches": z["touches"],
         "highs": z["highs"], "lows": z["lows"], "t": z["t_first"], "t_last": z["t_last"]}
    d.update(extra)
    return d


def build_poi(series: dict, price: float, above: int = 3, below: int = 3) -> list[dict]:
    """series: {"1W": c1w, "1D": c1d, "4h": c4h, "1h": c1h} — закрытые свечи.

    1W/1D — основные зоны: места, где цена сильно разворачивалась не раз за всю
    историю. 1D-зона, в которую попал недельный ориентир, получает weekly=True.
    4h/1h — дополнительные локальные зоны. Возвращаются ближайшие к цене.
    """
    out = []
    weekly = []
    c = series.get("1W")
    if c is not None and len(c) >= 40:
        weekly = find_poi_htf(c, **HTF_SETS["1Wmark"])
        for z in nearest(find_poi_htf(c, **HTF_SETS["1W"]), price, above, below):
            out.append(_pack("1W", z))
    c = series.get("1D")
    if c is not None and len(c) >= 120:
        for z in nearest(_dedup(find_poi_v2(c, **V2_SETS["1D"])), price, above, below):
            wk = any(z["lo"] < w["hi"] and w["lo"] < z["hi"] for w in weekly)
            out.append(_pack("1D", z, weekly=wk, kind=z["kind"], extreme=z["extreme"]))
    for tf in ("4h", "1h", "15m"):
        c = series.get(tf)
        if c is None or len(c) < 50:
            continue
        for z in nearest(_dedup(find_poi_v2(c, **V2_SETS[tf])), price, above, below):
            out.append(_pack(tf, z, kind=z["kind"], extreme=z["extreme"]))
    return out


# ═══════════════ старшие зоны: 1W и 1D (методичка «BTC-анализ», гл. 2–3) ═══════════════
def _pivot_moves(c, k, move_atr, horizon):
    """Свинги ряда c с «силой»: отход цены от экстремума ≥ move_atr·ATR за horizon свечей."""
    hs, ls = pivots(c, k)
    a = atr(c)
    out = []
    n = len(c)
    for i in hs:
        j = min(n, i + 1 + horizon)
        if j <= i + 1:
            continue
        mv = float(c[i, 2] - c[i + 1:j, 3].min())
        if mv >= move_atr * a[i]:
            out.append((int(i), "H", float(c[i, 2]), float(max(c[i, 1], c[i, 4])), mv / a[i]))
    for i in ls:
        j = min(n, i + 1 + horizon)
        if j <= i + 1:
            continue
        mv = float(c[i + 1:j, 2].max() - c[i, 3])
        if mv >= move_atr * a[i]:
            out.append((int(i), "L", float(c[i, 3]), float(min(c[i, 1], c[i, 4])), mv / a[i]))
    return sorted(out)


def find_poi_htf(c: np.ndarray, k: int = 2, w_atr: float = 1.5, min_touch: int = 3,
                 move_atr: float = 1.5, horizon: int = 8, bounds: str = "tips",
                 both_sides: bool = False, min_gap: int = 3, max_zones: int = 40) -> list[dict]:
    """Старшие зоны интереса: места, где цена НЕ РАЗ сильно разворачивалась.

    Берутся только сильные развороты (отход ≥ move_atr·ATR), точки разворота
    группируются по цене; зона — полоса шириной ≤ w_atr·ATR с ≥ min_touch
    разными разворотами за всю историю (все циклы).
    """
    n = len(c)
    if n < 6 * k + 10:
        return []
    pm = _pivot_moves(c, k, move_atr, horizon)
    if len(pm) < min_touch:
        return []
    idx = np.array([p[0] for p in pm])
    typ = np.array([p[1] for p in pm])
    tip = np.array([p[2] for p in pm])
    body = np.array([p[3] for p in pm])
    mv = np.array([p[4] for p in pm])
    a = atr(c)
    wmax = w_atr * float(np.median(a[-100:]))
    order = np.argsort(tip)
    m = len(order)
    cand = []
    for s in range(m):
        lo, hi = tip[order[s]], tip[order[s]]
        mem = [order[s]]
        for e in range(s + 1, m):
            j = order[e]
            if tip[j] - lo > wmax:
                break
            hi = tip[j]
            mem.append(j)
        times = sorted(idx[mem])
        distinct = 1 + sum(1 for x, y in zip(times, times[1:]) if y - x >= min_gap)
        kinds = set(typ[mem])
        if distinct < min_touch or (both_sides and len(kinds) < 2):
            continue
        t = tip[mem]; b = body[mem]
        if bounds == "tips":
            zlo, zhi = float(t.min()), float(t.max())
        elif bounds == "bodies":
            zlo, zhi = float(b.min()), float(b.max())
        else:  # "rej": от краёв тел до кончиков теней
            zlo, zhi = float(min(t.min(), b.min())), float(max(t.max(), b.max()))
        last = int(idx[mem].max())
        cand.append({"lo": zlo, "hi": zhi, "touches": distinct,
                     "highs": int(sum(typ[mem] == "H")), "lows": int(sum(typ[mem] == "L")),
                     "first": int(idx[mem].min()), "last": last,
                     "strength": float(mv[mem].sum()),
                     "score": distinct + 0.15 * float(mv[mem].sum()) / distinct + 0.5 * (len(kinds) == 2)})
    cand.sort(key=lambda z: -z["score"])
    out = []
    for z in cand:
        if any(z["lo"] < y["hi"] and y["lo"] < z["hi"] for y in out):
            continue
        out.append(z)
        if len(out) >= max_zones:
            break
    for z in out:
        z["t_first"] = int(c[z["first"], 0]) // 1000
        z["t_last"] = int(c[z["last"], 0]) // 1000
    return out


# ═══════════ зоны интереса по методичке «Урок 1. Зоны интереса» (код — Nemotron, .nemotron/poi_v2.py) ═══════════
# Вершины «3 + 2», границы по ТЕЛАМ свечей вершин, экстремумная/предполагаемая зона — с тенью,
# разнонаправленные вершины одного коридора — одна зона, отсев вершин без значимого движения.
# Параметры сверены с разметкой трейдера: BTC 1D, рис. 28 методички (3 зоны) и урок BTC-анализа
# 06.08.2026 (3 зоны) — все 6 с IoU ≥ 0.5; зоны со скринов Strategy/ на ТФ графика — найдено 74 %.
def find_poi_v2(c, n_counter=2, min_main=3, move_atr=1.5, horizon=10,
                min_touch=1, lookback_extreme=60, max_zones=40, max_w_atr=2.0) -> list[dict]:
    from dal_structure import pivots_33

    # 1. Вершины
    hs, ls, known = pivots_33(c, n_counter)
    n = len(c)
    if n == 0:
        return []

    # ATR массив
    atr_arr = atr(c, 14)
    atr_median = float(np.nanmedian(atr_arr)) if np.any(~np.isnan(atr_arr)) else 1.0
    tol = 0.1 * atr_median

    # 2. Свечной набор «3» в основную сторону
    def _count_steps_high(start_idx, end_idx):
        """Зелёные ступени: close > open и close выше всех предыдущих close на участке."""
        max_close = -np.inf
        steps = 0
        for k in range(start_idx, end_idx + 1):
            o, cl = c[k, 1], c[k, 4]
            if cl > o and cl > max_close:
                steps += 1
                max_close = cl
        return steps

    def _count_steps_low(start_idx, end_idx):
        """Красные ступени: close < open и close ниже всех предыдущих close на участке."""
        min_close = np.inf
        steps = 0
        for k in range(start_idx, end_idx + 1):
            o, cl = c[k, 1], c[k, 4]
            if cl < o and cl < min_close:
                steps += 1
                min_close = cl
        return steps

    # Собираем все вершины в общий список (idx, type)
    all_peaks = [(int(i), 'H') for i in hs] + [(int(i), 'L') for i in ls]
    all_peaks.sort(key=lambda x: x[0])

    # Для быстрого поиска предыдущей вершины противоположного типа
    hs_set = set(int(i) for i in hs)
    ls_set = set(int(i) for i in ls)

    # 3. Значимость + 4. Полоса по телу + 5. Экстремумная вершина
    bands = []  # список dict: lo, hi, idx, type, move_atr, extreme, body_lo, body_hi
    for idx, typ in all_peaks:
        if idx >= n:
            continue

        # --- 2. Проверка ступеней ---
        if typ == 'H':
            # предыдущая вершина-лой
            prev_lows = [i for i in ls if i < idx]
            start = prev_lows[-1] if prev_lows else max(0, idx - 30)
            steps = _count_steps_high(start, idx)
        else:
            prev_highs = [i for i in hs if i < idx]
            start = prev_highs[-1] if prev_highs else max(0, idx - 30)
            steps = _count_steps_low(start, idx)

        if steps < min_main:
            continue

        # --- 3. Значимость ---
        if typ == 'H':
            end_h = min(n, idx + 1 + horizon)
            move = c[idx, 2] - np.min(c[idx + 1:end_h, 3]) if idx + 1 < end_h else 0.0
        else:
            end_h = min(n, idx + 1 + horizon)
            move = np.max(c[idx + 1:end_h, 2]) - c[idx, 3] if idx + 1 < end_h else 0.0

        atr_val = atr_arr[idx] if not np.isnan(atr_arr[idx]) else atr_median
        if move < move_atr * atr_val:
            continue
        move_atr_ratio = move / atr_val if atr_val > 0 else 0.0

        # --- 4. Полоса по телу ---
        o, cl = c[idx, 1], c[idx, 4]
        body_lo = min(o, cl)
        body_hi = max(o, cl)

        # Доджи: расширить до 0.05 * ATR
        if body_hi - body_lo < 1e-12:
            half = 0.05 * atr_val
            body_lo -= half
            body_hi += half

        # Разворотная свеча i+1
        if idx + 1 < n:
            o1, cl1 = c[idx + 1, 1], c[idx + 1, 4]
            body1_lo = min(o1, cl1)
            body1_hi = max(o1, cl1)
            body1_h = body1_hi - body1_lo
            body_h = body_hi - body_lo
            if typ == 'H' and cl1 < o1 and body_h > 2 * body1_h and body1_h > 1e-12:
                body_lo, body_hi = body1_lo, body1_hi
            elif typ == 'L' and cl1 > o1 and body_h > 2 * body1_h and body1_h > 1e-12:
                body_lo, body_hi = body1_lo, body1_hi

        # --- 5. Экстремумная вершина ---
        extreme = False
        band_lo, band_hi = body_lo, body_hi
        lb_start = max(0, idx - lookback_extreme)
        if typ == 'H':
            if idx > 0 and c[idx, 2] >= np.max(c[lb_start:idx, 2]):
                extreme = True
                band_hi = c[idx, 2]  # включаем тень
        else:
            if idx > 0 and c[idx, 3] <= np.min(c[lb_start:idx, 3]):
                extreme = True
                band_lo = c[idx, 3]  # включаем тень

        bands.append({
            'lo': band_lo,
            'hi': band_hi,
            'idx': idx,
            'type': typ,
            'move_atr': move_atr_ratio,
            'extreme': extreme,
            'body_lo': body_lo,
            'body_hi': body_hi,
        })

    if not bands:
        return []

    # 6. Объединение в зоны (жадный алгоритм по нижней границе)
    bands.sort(key=lambda b: b['lo'])
    zones = []
    cur = None
    for b in bands:
        if cur is None:
            cur = {
                'lo': b['lo'],
                'hi': b['hi'],
                'members': [b],
            }
        else:
            # пересечение с допуском tol
            # методичка: не склеивать далёкие реакции в одну гигантскую зону
            if (b['lo'] <= cur['hi'] + tol and b['hi'] >= cur['lo'] - tol
                    and max(cur['hi'], b['hi']) - min(cur['lo'], b['lo']) <= max_w_atr * atr_median):
                cur['lo'] = min(cur['lo'], b['lo'])
                cur['hi'] = max(cur['hi'], b['hi'])
                cur['members'].append(b)
            else:
                zones.append(cur)
                cur = {
                    'lo': b['lo'],
                    'hi': b['hi'],
                    'members': [b],
                }
    if cur is not None:
        zones.append(cur)

    # 7. Формирование выходных словарей зон
    out = []
    for z in zones:
        mems = z['members']
        touches = len(mems)
        if touches < min_touch:
            continue

        highs = [m['idx'] for m in mems if m['type'] == 'H']
        lows = [m['idx'] for m in mems if m['type'] == 'L']
        first_idx = min(m['idx'] for m in mems)
        last_idx = max(m['idx'] for m in mems)
        extreme_flag = any(m['extreme'] for m in mems)
        strength = sum(m['move_atr'] for m in mems)
        verified = touches >= 2
        kind = "предполагаемая" if touches == 1 else "подтверждённая"
        score = touches + 0.2 * strength / touches if touches > 0 else 0.0

        out.append({
            'lo': float(z['lo']),
            'hi': float(z['hi']),
            'touches': touches,
            'highs': len(highs),
            'lows': len(lows),
            'first': int(first_idx),
            'last': int(last_idx),
            'extreme': extreme_flag,
            'verified': verified,
            'kind': kind,
            'strength': float(strength),
            'score': float(score),
            't_first': int(c[first_idx, 0]) // 1000,
            't_last': int(c[last_idx, 0]) // 1000,
        })

    # 8. Сортировка и ограничение
    out.sort(key=lambda z: z['score'], reverse=True)
    return out[:max_zones]


def _dedup(zs):
    """Для экрана: перекрывающиеся зоны (> 30 % меньшей) не дублируем — остаётся
    подтверждённая / более сильная (иначе на одном месте лежат 2–3 прямоугольника)."""
    keep = []
    for z in sorted(zs, key=lambda z: (z.get('verified', False), z['score']), reverse=True):
        if any(min(z['hi'], k['hi']) - max(z['lo'], k['lo']) > 0.3 * min(z['hi'] - z['lo'], k['hi'] - k['lo'])
               for k in keep):
            continue
        keep.append(z)
    return keep


V2_SETS = {
    "1D": dict(max_w_atr=1.0, move_atr=2.0, min_touch=1),    # СТФ: достаточно 1 вершины (предполагаемая)
    "4h": dict(max_w_atr=1.0, move_atr=2.0, min_touch=1),
    "1h": dict(max_w_atr=1.0, move_atr=2.0, min_touch=2),    # МТФ: минимум 2 вершины
    "15m": dict(max_w_atr=1.0, move_atr=2.0, min_touch=2),
}
