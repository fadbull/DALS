#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dal_tools.py — алгоритмическая разметка Smart Money поверх уровней DAL.

Реализованы ТОЛЬКО те инструменты, правило построения которых удалось
подтвердить сверкой скриншотов трейдера с реальными данными Bybit:

    FVG        — имбаланс из трёх свечей, непогашенный
    OB         — ордер-блок: последняя противоположная свеча перед импульсом,
                 сломавшим структуру; зона = её high–low (подтверждено на
                 4h свече 18.10 16:00 с точностью 0.6 $)
    FibDiv     — сетки 1D/4h/1h/15m по правилам методички (dal_fibdiv.py)
    PDH/PDL    — экстремумы прошлого дня, PWH/PWL — прошлой недели
    D/W OPEN   — открытия дня и недели

НЕ реализовано намеренно: киллзоны (нужен выбор сессий), CME-гэп (нужны данные
CME), метки SO/V/D/! (значение не расшифровано).
"""

from __future__ import annotations

import datetime as dt
import numpy as np

UTC = dt.timezone.utc
DAY_MS = 86_400_000

FIB_RETR = [0.236, 0.382, 0.5, 0.618, 0.705, 0.786, 0.86]
FIB_EXT = [-0.18, -0.27, -0.618]


# ─────────────────────────── агрегация ───────────────────────────
def resample_ohlc(k: np.ndarray, minutes: int) -> np.ndarray:
    """1m массив (ts,o,h,l,c,v) → свечи нужного ТФ."""
    if not len(k):
        return np.empty((0, 6))
    step = minutes * 60_000
    bucket = (k[:, 0] // step * step).astype(np.int64)
    edges = np.nonzero(np.diff(bucket))[0] + 1
    starts = np.concatenate([[0], edges])
    ends = np.concatenate([edges, [len(k)]])
    out = np.empty((len(starts), 6))
    for n, (s, e) in enumerate(zip(starts, ends)):
        out[n] = [bucket[s], k[s, 1], k[s:e, 2].max(), k[s:e, 3].min(), k[e - 1, 4], k[s:e, 5].sum()]
    return out


# ──────────────────────────── свинги ─────────────────────────────
def swings(c: np.ndarray, k: int = 2):
    """Фрактальные экстремумы: индексы (highs, lows)."""
    hi, lo = [], []
    for i in range(k, len(c) - k):
        win_h = c[i - k:i + k + 1, 2]
        win_l = c[i - k:i + k + 1, 3]
        if c[i, 2] == win_h.max() and (win_h.argmax() == k):
            hi.append(i)
        if c[i, 3] == win_l.min() and (win_l.argmin() == k):
            lo.append(i)
    return hi, lo


# ───────────────────────────── FVG ───────────────────────────────
def find_fvg(c: np.ndarray, max_n: int = 8, min_rel: float = 0.0006):
    """Непогашенные имбалансы. Возвращает список зон."""
    out = []
    n = len(c)
    for i in range(1, n - 1):
        a, b = c[i - 1], c[i + 1]
        lo = hi = None
        if a[2] < b[3]:                      # бычий разрыв
            lo, hi, side = a[2], b[3], "up"
        elif a[3] > b[2]:                    # медвежий разрыв
            lo, hi, side = b[2], a[3], "down"
        if lo is None or (hi - lo) / lo < min_rel:
            continue
        # погашен ли: цена после формирования прошла зону насквозь
        tail = c[i + 2:]
        if len(tail):
            if side == "up" and tail[:, 3].min() <= lo:
                continue
            if side == "down" and tail[:, 2].max() >= hi:
                continue
        out.append({"t": int(b[0]) // 1000, "lo": float(lo), "hi": float(hi), "side": side})
    return out[-max_n:]


# ────────────────────────── ордер-блоки ──────────────────────────
def find_ob(c: np.ndarray, max_n: int = 4, k: int = 2):
    """
    Классическое SMC-определение: находим слом структуры (close пробил
    предыдущий свинг), затем берём последнюю свечу противоположного цвета
    перед импульсом. Зона = её диапазон high–low.
    """
    hi_idx, lo_idx = swings(c, k)
    out = []
    n = len(c)
    for i in range(k + 1, n):
        prev_hi = [j for j in hi_idx if j < i - 1]
        prev_lo = [j for j in lo_idx if j < i - 1]
        # бычий слом
        if prev_hi and c[i, 4] > c[prev_hi[-1], 2]:
            j = i - 1
            while j > max(0, i - 25) and c[j, 4] >= c[j, 1]:
                j -= 1
            if c[j, 4] < c[j, 1]:
                out.append({"t": int(c[j, 0]) // 1000, "lo": float(c[j, 3]),
                            "hi": float(c[j, 2]), "side": "up"})
        # медвежий слом
        if prev_lo and c[i, 4] < c[prev_lo[-1], 3]:
            j = i - 1
            while j > max(0, i - 25) and c[j, 4] <= c[j, 1]:
                j -= 1
            if c[j, 4] > c[j, 1]:
                out.append({"t": int(c[j, 0]) // 1000, "lo": float(c[j, 3]),
                            "hi": float(c[j, 2]), "side": "down"})
    # убрать дубли и погашенные
    seen, uniq = set(), []
    for z in out:
        key = (round(z["lo"], 4), round(z["hi"], 4))
        if key in seen:
            continue
        seen.add(key)
        after = c[c[:, 0] > z["t"] * 1000]
        if len(after):
            if z["side"] == "up" and after[:, 3].min() < z["lo"]:
                continue
            if z["side"] == "down" and after[:, 2].max() > z["hi"]:
                continue
        uniq.append(z)
    return uniq[-max_n:]


# ──────────────────────────── фибо ───────────────────────────────
def swing_points(c: np.ndarray, k: int):
    """Свинги по порядку времени + «незакрытый» экстремум на хвосте.

    Фрактал подтверждается только через k баров, поэтому свежий экстремум
    он пропускает — трейдер же тянет сетку до текущего максимума/минимума.
    """
    hi, lo = swings(c, k)
    pts = [(i, "H", float(c[i, 2])) for i in hi] + [(i, "L", float(c[i, 3])) for i in lo]
    pts.sort()
    if len(c) > k + 1:
        tail = len(c) - (k + 1)
        j_hi = tail + int(np.argmax(c[tail:, 2]))
        j_lo = tail + int(np.argmin(c[tail:, 3]))
        last_t = pts[-1][1] if pts else None
        # добираем хвост только противоположного типа — чтобы получилась нога
        if last_t != "H" and (not hi or c[j_hi, 2] > c[hi[-1], 2]):
            pts.append((j_hi, "H", float(c[j_hi, 2])))
        if last_t != "L" and (not lo or c[j_lo, 3] < c[lo[-1], 3]):
            pts.append((j_lo, "L", float(c[j_lo, 3])))
        pts.sort()
    return pts


def legs(c: np.ndarray, k: int):
    """Ноги между соседними противоположными свингами."""
    out = []
    pts = swing_points(c, k)
    for (i1, t1, p1), (i2, t2, p2) in zip(pts, pts[1:]):
        if t1 == t2 or i2 <= i1:
            continue
        out.append({"i0": i1, "i1": i2, "p_start": p1, "p_end": p2,
                    "bars": i2 - i1, "size": abs(p2 - p1),
                    "dir": "up" if p2 > p1 else "down"})
    return out


def fib_grid(c: np.ndarray, k: int = 2, min_rel: float = 0.004,
             pick: str = "dominant", min_bars: int = 1, window: int | None = None):
    """
    Сетка Фибоначчи на импульсе.

    ЯКОРЯ (сверено с тремя сетками трейдера, совпадение до цента):
        0 — КОНЕЦ импульса, 1 — его НАЧАЛО.
    Тогда 0.618–0.786 ложатся туда, куда цена откатывает против движения,
    то есть в зону входа по тренду.

    pick="dominant" — самая крупная нога в окне (старший импульс),
    pick="last"     — последняя нога (коррекция).
    """
    if len(c) < 2 * k + 3:
        return None
    src = c if window is None else c[-window:]
    if len(src) < 2 * k + 3:
        return None
    cand = [l for l in legs(src, k)
            if l["bars"] >= min_bars and l["size"] >= abs(src[l["i0"], 4]) * min_rel]
    if not cand:
        return None
    leg = max(cand, key=lambda l: l["size"]) if pick == "dominant" else cand[-1]

    a = leg["p_end"]        # 0 — конец импульса
    b = leg["p_start"]      # 1 — начало
    rng = b - a
    levels = {"0": a, "1": b}
    for f in FIB_RETR + FIB_EXT:
        levels[f"{f:g}"] = a + rng * f
    return {
        "t0": int(src[leg["i1"], 0]) // 1000, "p0": float(a),   # 0 — позже по времени
        "t1": int(src[leg["i0"], 0]) // 1000, "p1": float(b),   # 1 — раньше
        "dir": leg["dir"], "bars": leg["bars"], "size": float(leg["size"]),
        "levels": {kk: float(vv) for kk, vv in levels.items()},
        "ote": sorted([float(a + rng * 0.618), float(a + rng * 0.786)]),
    }


# ───────────────────── опорные уровни периодов ───────────────────
def session_levels(k: np.ndarray, now_ms: int, c1d: np.ndarray | None = None) -> dict:
    """PDH/PDL/PWH/PWL и открытия — вместе со временем экстремума,
    чтобы на графике нарисовать короткий отрезок от самой вершины."""
    d = dt.datetime.fromtimestamp(now_ms / 1000, UTC)
    day0 = int(dt.datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp() * 1000)
    wk0 = day0 - d.weekday() * DAY_MS
    ts = k[:, 0]

    def extremes(t0, t1):
        m = (ts >= t0) & (ts < t1)
        if not m.any():
            return None, None
        idx = np.nonzero(m)[0]
        hi = idx[int(np.argmax(k[idx, 2]))]
        lo = idx[int(np.argmin(k[idx, 3]))]
        return ({"price": float(k[hi, 2]), "t": int(k[hi, 0]) // 1000},
                {"price": float(k[lo, 3]), "t": int(k[lo, 0]) // 1000})

    def opening(t0):
        m = ts >= t0
        if not m.any():
            return None
        i = int(np.nonzero(m)[0][0])
        return {"price": float(k[i, 1]), "t": int(k[i, 0]) // 1000}

    pdh, pdl = extremes(day0 - DAY_MS, day0)
    pwh, pwl = extremes(wk0 - 7 * DAY_MS, wk0)
    mo0 = int(dt.datetime(d.year, d.month, 1, tzinfo=UTC).timestamp() * 1000)
    pm = dt.datetime(d.year - (d.month == 1), 12 if d.month == 1 else d.month - 1, 1, tzinfo=UTC)
    pm0 = int(pm.timestamp() * 1000)
    pmh = pml = None
    if len(ts) and ts[0] <= pm0 + 60_000:
        pmh, pml = extremes(pm0, mo0)                  # минуток хватает на весь прошлый месяц
    elif c1d is not None and len(c1d):
        # прошлый месяц — по дневкам; время пика уточняем по минуткам, если день есть в кэше
        m = (c1d[:, 0] >= pm0) & (c1d[:, 0] < mo0)
        if m.any():
            dd = c1d[m]
            out2 = []
            for col, fn in ((2, np.argmax), (3, np.argmin)):
                r = dd[int(fn(dd[:, col]))]
                it = {"price": float(r[col]), "t": int(r[0]) // 1000}
                mm = (ts >= r[0]) & (ts < r[0] + DAY_MS)
                if mm.any():
                    idx = np.nonzero(mm)[0]
                    j = idx[int(fn(k[idx, col]))]
                    it["t"] = int(k[j, 0]) // 1000
                out2.append(it)
            pmh, pml = out2

    def swept(it, after, up):
        """Когда уровень сняли (тенью прошли за него) после конца периода."""
        if it is None:
            return it
        m = ts >= after
        if m.any():
            idx = np.nonzero(m)[0]
            hit = idx[k[idx, 2] > it["price"]] if up else idx[k[idx, 3] < it["price"]]
            it["t_swept"] = int(k[hit[0], 0]) // 1000 if len(hit) else None
        return it
    swept(pdh, day0, True); swept(pdl, day0, False)
    swept(pwh, wk0, True); swept(pwl, wk0, False)
    swept(pmh, mo0, True); swept(pml, mo0, False)
    out = {"PDH": pdh, "PDL": pdl, "PWH": pwh, "PWL": pwl, "PMH": pmh, "PML": pml,
           "D OPEN": opening(day0), "W OPEN": opening(wk0)}
    return {kk: vv for kk, vv in out.items() if vv is not None}


# ──────────────────────── сборка для HTML ────────────────────────
def daily_to_array(daily: list[dict]) -> np.ndarray:
    """Дневные свечи из API → массив (ts_ms, o, h, l, c, v)."""
    if not daily:
        return np.empty((0, 6))
    return np.array([[d["time"] * 1000, d["open"], d["high"], d["low"], d["close"], 0.0]
                     for d in daily], dtype=float)


def build_tools(k: np.ndarray, now_ms: int, daily: list[dict] | None = None,
                h4: np.ndarray | None = None, d_long: np.ndarray | None = None,
                w_long: np.ndarray | None = None) -> dict:
    """
    Весь набор разметки для одного инструмента.

    Fib Div, по разметке трейдера:
      • старшая сетка — на ДНЕВНОМ импульсе. Сверка его скриншотов с историей
        показала «ноги» длиной 5–18 дней (170, 428 и 130 часов), это дневной
        масштаб, а не 4h.
      • младшая — на коррекционном импульсе 1h внутри старшего (его сетки
        на 15m/30m графиках имели ноги 3–20 часов).
    """
    c15 = resample_ohlc(k, 15)
    c1h = resample_ohlc(k, 60)
    c4h = resample_ohlc(k, 240)
    c1d = daily_to_array(daily) if daily else resample_ohlc(k, 1440)

    # Зоны интереса (POI). Ордер-блок — частный случай POI, не отдельная
    # конструкция: трейдер сам относит к POI и ордер-блоки, и FVG.
    # 1D — та самая разметка, которую он делает на дневном графике
    # и переносит на младшие ТФ.
    zones = []
    for tf, cc, nmax in (("1D", c1d, 5), ("4h", c4h, 6), ("1h", c1h, 8)):
        if len(cc) < 10:
            continue
        for z in find_ob(cc, max_n=nmax):
            zones.append({**z, "kind": "OB", "tf": tf})
    for tf, cc, nmax in (("1D", c1d, 4), ("4h", c4h, 5), ("1h", c1h, 8), ("15m", c15, 8)):
        if len(cc) < 10:
            continue
        for z in find_fvg(cc, max_n=nmax):
            zones.append({**z, "kind": "FVG", "tf": tf})
    # отсекаем зоны, улетевшие от цены — на графике они всё равно не видны
    last = float(k[-1, 4])
    zones = [z for z in zones if 0.85 * last <= (z["lo"] + z["hi"]) / 2 <= 1.15 * last]

    c5 = resample_ohlc(k, 5)
    fibs = build_fibdiv(k, {"1D": c1d, "4h": c4h, "1h": c1h, "15m": c15, "5m": c5})
    fib_main = next((g for g in fibs if g["tf"] == "1D" and g["role"] == "main"), None)
    fib_corr = next((g for g in fibs if g["tf"] == "4h" and g["role"] == "main"), None)

    # Структура и имбалансы (методички «Структура», SMS) — для каждого ТФ графика
    from dal_structure import build_structure
    from dal_fvg import build_fvgs
    # Свинг 2 (классический 5-свечный фрактал) — так размечает его индикатор:
    # сверка 353 меток HH/HL/LH/LL со скринов — найдено 87 %, метка совпала в 88 %;
    # при свинге 5 находится лишь 59 %. Крупная структура (свинг 5) — опцией.
    c3 = resample_ohlc(k, 3)
    cw = w_long[w_long[:, 0] <= now_ms] if w_long is not None else None
    cw = cw if cw is not None and len(cw) >= 30 else None
    structure, structure5, structure33 = {}, {}, {}
    tfs = {"1": k, "3": c3, "5": c5, "15": c15, "60": c1h, "240": c4h, "1440": c1d, "10080": cw}
    lower = {"5": "1", "15": "5", "60": "15", "240": "60", "1440": "240", "10080": "1440"}  # inBoS — по младшему ТФ
    for key, cc in tfs.items():
        if cc is None:
            continue
        for dst, kk, ki in ((structure, 2, 1), (structure5, 5, 2), (structure33, 33, 2)):
            try:
                dst[key] = build_structure(cc[-1500:], k=kk, k_int=ki, c_in=tfs.get(lower.get(key)))
            except Exception as exc:                       # noqa: BLE001
                dst[key] = {"error": str(exc)}
    fvg = build_fvgs({"5m": c5, "15m": c15, "1h": c1h, "4h": c4h, "1D": c1d}, last)

    # Зоны интереса: 4h — по истории с биржи (~полгода), 1h — из минуток
    from dal_poi import build_poi
    c4_long = h4[h4[:, 0] < now_ms - 4 * 3_600_000] if h4 is not None and len(h4) else c4h[:-1]
    # 1W/1D — длинная история прямо с биржи (D ~1000 баров, W ~400); без неё — свои дневки
    def closed(a, step_ms):
        return a[a[:, 0] + step_ms <= now_ms] if a is not None and len(a) else None
    d_poi = closed(d_long, 86_400_000)
    if d_poi is None:
        d_poi = c1d[:-1] if len(c1d) else None
    poi = build_poi({"1W": closed(w_long, 7 * 86_400_000), "1D": d_poi,
                     "4h": c4_long, "1h": c1h[:-1], "15m": c15[:-1][-3000:]}, last)

    # Блоки D/S (OB, Demand/Supply, SCOB, Breaker) и ликвидность
    from dal_blocks import build_blocks
    from dal_liquidity import build_liquidity
    blocks = build_blocks({"5m": c5, "15m": c15, "1h": c1h, "4h": c4h, "1D": c1d}, last)
    liquidity = {}
    for key, cc in (("1", k), ("3", c3), ("5", c5), ("15", c15), ("60", c1h), ("240", c4h), ("1440", c1d), ("10080", cw)):
        if cc is None:
            continue
        try:
            liquidity[key] = build_liquidity(cc)
        except Exception as exc:                           # noqa: BLE001
            liquidity[key] = {"error": str(exc)}

    return {"zones": zones, "fibs": fibs, "poi": poi, "blocks": blocks, "liquidity": liquidity, "fib_main": fib_main, "fib_corr": fib_corr,
            "structure": structure, "structure5": structure5, "structure33": structure33, "fvg": fvg,
            "sessions": session_levels(k, now_ms, c1d)}


# ──────────────────────────── FibDiv ─────────────────────────────
# Окна истории по ТФ: сетки старше этого трейдер уже не держит.
FIB_LOOKBACK = {"1D": 120, "4h": 180, "1h": 240, "15m": 288, "5m": 576}
TF_MS = {"1D": DAY_MS, "4h": 4 * 3_600_000, "1h": 3_600_000, "15m": 900_000, "5m": 300_000}


def build_fibdiv(k: np.ndarray, series: dict) -> list[dict]:
    """
    Сетки FibDiv по ТФ (см. dal_fibdiv.py). Только закрытые свечи.
    PoC swing — POC объёма всего импульса (1m, 150 корзин): сверка 27.11 BTC,
    у трейдера 64 897, по 1D-импульсу 81 967 → 57 720 выходит 64 913.
    """
    from dal_fibdiv import grids_for_tf
    try:
        from dal_levels import volume_profile
    except Exception:                                       # noqa: BLE001
        volume_profile = None
    out = []
    for tf, cc in series.items():
        if len(cc) < 20:
            continue
        for g in grids_for_tf(cc[:-1], tf, lookback=FIB_LOOKBACK[tf]):
            g["poc"] = None
            if volume_profile is not None and len(k):
                a, b = g["t1"] * 1000, g["t0"] * 1000 + TF_MS[tf]
                if k[0, 0] <= a:
                    m = (k[:, 0] >= a) & (k[:, 0] < b)
                    if m.sum() > 10:
                        g["poc"] = volume_profile(k[m, 2], k[m, 3], k[m, 5], 150, 70)[0]
            out.append(g)
    return out
