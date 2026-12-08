#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dal_fibdiv.py — сетка Фибоначчи крупного капитала (FibDiv) по методичке.

Правила (методичка FibDiv, гл. 3–4):

  • Импульс подтверждён, когда после него сформировались 3 контртрендовые
    свечи (для роста — 3 красные). Вторая обязана закрыться телом глубже
    первой. Между ними допускаются любые свечи того же цвета, что импульс.
  • Ни одна свеча до конца коррекции не закрывается телом за экстремумом
    первой коррекционной свечи. Закрылась — коррекции не было, импульс
    продолжается, точка 0 переносится.
  • Исключение: если уже 1-я или 2-я коррекционная свеча дошла до 0.618 —
    коррекция состоялась, третью свечу не ждём.
  • Точка 1 — крайняя тень начала импульса. Точка 0 — тень последней
    импульсной свечи ПЕРЕД первой коррекционной; тень самой коррекционной
    свечи, даже если ушла дальше, в 0 не попадает.
  • Сетка: 0.236 … 0.86, расширения −0.18 / −0.27 / −0.618.
  • До подтверждения: прокол точки 1 — импульса нет. После подтверждения
    сетку снимает только закрытие ТЕЛОМ за точкой 1 (острый теневой свип с
    возвратом — не отмена). Касание −0.618 тенью или телом — сетка исполнена
    на 100 % и снимается (шпаргалка FibDiv, «4 правила удаления»).
  • Цели зависят от глубины коррекции, меряемой по ТЕЛАМ (закрытиям):
        тела не глубже 0.618 (откат ≥ 0.5)   → −0.18/−0.27 … −0.618
        тела в 0.618–0.786                   → −0.18/−0.27
        мелкая (< 0.5) или очень глубокая (> 0.786) → 0 … −0.18/−0.27

Расчёт причинный: каждое решение принимается по уже закрытым свечам.
"""

from __future__ import annotations

import numpy as np

FIB_KEYS = [1, 0.86, 0.786, 0.705, 0.618, 0.5, 0.382, 0.236, 0, -0.18, -0.27, -0.618]


def _key(f: float) -> str:
    return f"{f:g}"


def atr(c: np.ndarray, n: int = 14) -> np.ndarray:
    h, l, cl = c[:, 2], c[:, 3], c[:, 4]
    pc = np.concatenate([[cl[0]], cl[:-1]])
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    out = np.empty_like(tr)
    a = 0.0
    for i, v in enumerate(tr):
        a = v if i == 0 else (a * (n - 1) + v) / n
        out[i] = a
    return out


def _local_extrema(c: np.ndarray, k: int):
    """Кандидаты в точку 1: локальные минимумы (для роста) и максимумы."""
    lows, highs = [], []
    n = len(c)
    for i in range(n):
        a, b = max(0, i - k), min(n, i + k + 1)
        if c[i, 3] <= c[a:b, 3].min():
            lows.append(i)
        if c[i, 2] >= c[a:b, 2].max():
            highs.append(i)
    return lows, highs


def _simulate(c: np.ndarray, s: int, d: int, min_size: np.ndarray, a: np.ndarray | None = None,
              spike_atr: float = 2.2):
    """
    Ведём импульс от точки 1 в баре s. d=+1 — рост, d=−1 — падение.
    Возвращает подтверждённый импульс или None.
    Цвета приводим к «направлению»: x = d * цена, тогда рост и падение
    обрабатываются одним кодом (импульс всегда «вверх» по x).
    """
    o, h, l, cl = c[:, 1], c[:, 2], c[:, 3], c[:, 4]
    if d > 0:
        X_hi, X_lo, X_o, X_c = h, l, o, cl
    else:
        X_hi, X_lo, X_o, X_c = -l, -h, -o, -cl
    n = len(c)
    p1 = X_lo[s]
    e = None              # последняя импульсная свеча
    p0 = None             # экстремум импульса по импульсным свечам
    corr: list[int] = []  # коррекционные свечи текущей попытки
    for i in range(s + 1, n):
        if X_lo[i] < p1:                       # пробили точку 1 до подтверждения
            return None
        imp = X_c[i] > X_o[i]                  # свеча по направлению импульса
        cnt = X_c[i] < X_o[i]                  # контртрендовая
        if not corr:
            if imp:
                e = i
                p0 = X_hi[i] if p0 is None else max(p0, X_hi[i])
            elif cnt and e is not None:
                corr = [i]
        else:
            ref = corr[0]
            # импульсная свеча обновила экстремум — импульс продолжился
            # (сверка 20.11 ETH 1h: 0 трейдера = 1716.17, новый лой
            # красной свечи посреди начавшейся коррекции)
            if imp and X_hi[i] > p0:
                corr = []
                e = i
                p0 = X_hi[i] if p0 is None else max(p0, X_hi[i])
                continue
            if X_c[i] > X_hi[ref]:             # закрытие телом за 1-й коррекционной
                corr = []
                if imp:
                    e = i
                    p0 = X_hi[i] if p0 is None else max(p0, X_hi[i])
                continue
            if cnt and i != ref:
                if len(corr) == 1:
                    if X_c[i] < X_c[corr[0]]:  # 2-я глубже 1-й телом
                        corr.append(i)
                else:
                    corr.append(i)
        if not corr or p0 is None:
            continue
        # Точка 0 — тень последней импульсной свечи. Если же крайнюю тень дала свеча-«прострел»
        # (тень за телом > spike_atr·ATR — ликвидационный вынос), а тела потом шли дальше,
        # 0 ставится на последнюю импульсную свечу (сверка 07.12 BTC: 0 = 43 033, не 41 706;
        # 27.11 BTC 1h: тень 1.7 ATR — обычная, 0 остаётся на крайней тени 61 631).
        if a is not None and X_hi[e] < p0:
            j = s + 1 + int(np.argmax(X_hi[s + 1:e + 1]))
            body_j = max(X_o[j], X_c[j])
            if (X_hi[j] - body_j > spike_atr * a[j]
                    and j < e and np.maximum(X_o[j + 1:e + 1], X_c[j + 1:e + 1]).max() > body_j):
                p0 = X_hi[e]
        R = p0 - p1
        if R <= 0:
            continue
        lvl618 = p0 - 0.618 * R
        quick = len(corr) <= 2 and corr[-1] == i and X_lo[i] <= lvl618
        if len(corr) >= 3 or quick:
            if R < min_size[e]:
                # слишком мелко для этого ТФ — считаем частью импульса
                corr = []
                continue
            return {"s": s, "e": e, "conf": i, "rule": "0.618" if quick else "3 свечи",
                    "p1": float(d * p1), "p0": float(d * p0), "dir": "up" if d > 0 else "down"}
    return None


def find_impulses(c: np.ndarray, k: int = 2, size_atr: float = 3.0,
                  min_rel: float = 0.0) -> list[dict]:
    """Все подтверждённые импульсы ряда (обе стороны), без дублей по точке 0."""
    if len(c) < 2 * k + 3:
        return []
    a = atr(c)
    min_size = np.maximum(a * size_atr, c[:, 4] * min_rel)
    lows, highs = _local_extrema(c, k)
    groups: dict[tuple, list] = {}
    for d, starts in ((1, lows), (-1, highs)):
        for s in starts:
            imp = _simulate(c, s, d, min_size, a)
            if imp is not None:
                groups.setdefault((d, imp["e"]), []).append(imp)
    found = []
    for (d, _), cands in groups.items():
        cands.sort(key=lambda x: x["s"])
        best = cands[0]
        for nxt in cands[1:]:
            # Один конец, разные начала. По умолчанию — самое раннее начало
            # (крайняя тень). Но если от раннего начала цена сначала ушла и
            # вернулась глубже 0.618 этого хода ко второй тени — строим от
            # второй (методичка, гл. 6, кейс 6: «правильно от второй тени»).
            a, b = best["s"], nxt["s"]
            # глубину ухода меряем по закрытиям — тени выносов не в счёт
            if d > 0:
                m = c[a:b + 1, 4].max()
                span, back = m - best["p1"], m - nxt["p1"]
            else:
                m = c[a:b + 1, 4].min()
                span, back = best["p1"] - m, nxt["p1"] - m
            if span > 0 and back / span >= 0.618 and d * nxt["p1"] >= d * best["p1"]:
                best = nxt
        found.append(best)
    return sorted(found, key=lambda x: x["conf"])


def grid_levels(p0: float, p1: float) -> dict:
    R = p1 - p0
    return {_key(f): float(p0 + R * f) for f in FIB_KEYS}


def evaluate(c: np.ndarray, imp: dict) -> dict:
    """Жизненный цикл сетки после подтверждения: глубина, статус, цели."""
    d = 1 if imp["dir"] == "up" else -1
    p0, p1 = imp["p0"], imp["p1"]
    R = abs(p0 - p1)
    after = c[imp["e"] + 1:]
    lv = grid_levels(p0, p1)
    depth_body = depth_wick = 0.0
    status = "коррекция"
    ended = None
    hit = {"0": False, "-0.18": False, "-0.27": False}
    pierced = False
    cur_db = 0.0
    for j, r in enumerate(after):
        hi, lo, cl = r[2], r[3], r[4]
        # откат против импульса, в долях R
        if d > 0:
            db, dw = (p0 - cl) / R, (p0 - lo) / R
            beyond = lambda p: hi >= p                       # noqa: E731
        else:
            db, dw = (cl - p0) / R, (hi - p0) / R
            beyond = lambda p: lo <= p                       # noqa: E731
        # Отмена — закрытие ТЕЛОМ за точкой 1. Прокол тенью с возвратом —
        # манипуляция, сетка остаётся рабочей (методичка 4.3, крипто-оговорка;
        # сверка 07.11 ETH: трейдер держал сетку после прокола 1 тенью).
        cur_db = db
        if db >= 1.0:
            status, ended = "отменена: закрытие за точкой 1", j
            break
        if dw >= 1.0:
            pierced = True
        # глубину коррекции фиксируем, пока цена не ушла за 0 обратно
        if not hit["0"]:
            depth_body = max(depth_body, db)
            depth_wick = max(depth_wick, dw)
        for kk in ("0", "-0.18", "-0.27"):
            if beyond(lv[kk]):
                hit[kk] = True
        if beyond(lv["-0.618"]):
            status, ended = "исполнена: −0.618", j
            break
    if ended is None:
        if (hit["-0.27"] or hit["-0.18"]) and depth_body < 0.382 and 0.5 <= cur_db <= 0.618:
            status = "в зоне набора"
        elif (hit["-0.27"] or hit["-0.18"]) and depth_body < 0.382:
            # шпаргалка: откат был мелким (0.236–0.382) → от −0.18/−0.27 ждём возврата в 0.5–0.618
            status = "мелкий откат, −0.18/−0.27 взяты: ждём возврат в 0.5–0.618"
        elif hit["-0.27"] or hit["-0.18"]:
            status = "в зоне фиксации −0.18/−0.27"
        elif hit["0"]:
            status = "отработка: 0 пробит"
        elif depth_body >= 0.5:
            status = "в зоне набора"
        else:
            status = "ждём коррекцию в 0.5+"

    # цель по глубине коррекции (по телам)
    if 0.5 <= depth_body <= 0.618:
        target = ["-0.18", "-0.618"]
        target_txt = "−0.18/−0.27 … −0.618"
    elif 0.618 < depth_body <= 0.786:
        target = ["-0.18", "-0.27"]
        target_txt = "−0.18/−0.27"
    else:
        target = ["0", "-0.27"]
        target_txt = "0 … −0.18/−0.27"

    t_end = int(c[imp["e"] + 1 + ended, 0]) // 1000 if ended is not None else None
    return {
        "levels": lv,
        "ote": sorted([lv["0.618"], lv["0.786"]]),
        "depth_body": round(float(depth_body), 3),
        "depth_wick": round(float(depth_wick), 3),
        "status": status,
        "alive": ended is None,
        "pierced_1": pierced,
        "t_end": t_end,
        "target": target,
        "target_txt": target_txt,
    }


def _pack(src: np.ndarray, tf: str, imp: dict, ev: dict, role: str) -> dict:
    return {
        "tf": tf, "role": role, "dir": imp["dir"], "rule": imp["rule"],
        "t1": int(src[imp["s"], 0]) // 1000, "p1": imp["p1"],
        "t0": int(src[imp["e"], 0]) // 1000, "p0": imp["p0"],
        "t_conf": int(src[imp["conf"], 0]) // 1000,
        "size": abs(imp["p0"] - imp["p1"]),
        **ev,
    }


def _rng(imp):
    return min(imp["p0"], imp["p1"]), max(imp["p0"], imp["p1"])


def grids_for_tf(c: np.ndarray, tf: str, k: int = 2, size_atr: float = 2.5,
                 min_rel: float = 0.0, lookback: int | None = 300) -> list[dict]:
    """
    Сетки ТФ: main (старшая без родителей), against (крупнейшая встречная внутри main),
    with (крупнейшая по тренду внутри main), и «свежая» (alive[-1]) с флагом latest.
    Роли — стабильные идентификаторы. «Прочих» нет.
    """
    src = c if lookback is None else c[-lookback:]
    alive = []
    for imp in find_impulses(src, k, size_atr, min_rel):
        ev = evaluate(src, imp)
        if ev["alive"]:
            alive.append((imp, ev))
    if not alive:
        return []

    def parents(a):
        """Живые импульсы, внутри диапазона и после начала которых лежит a."""
        lo, hi = _rng(a)
        res = []
        for b, _ in alive:
            if b is a or b["s"] > a["s"]:
                continue
            blo, bhi = _rng(b)
            ext = 0.618 * (bhi - blo)
            if b["dir"] == "down":
                blo -= ext
            else:
                bhi += ext
            if abs(b["p0"] - b["p1"]) > hi - lo and blo <= lo and hi <= bhi:
                res.append(b)
        return res

    # main — самый свежий живой без родителей
    senior_imp = senior_ev = None
    for imp, ev in reversed(alive):
        if not parents(imp):
            senior_imp, senior_ev = imp, ev
            break
    if senior_imp is None:
        return []

    out = []
    used = set()

    def add(imp, ev, role):
        g = _pack(src, tf, imp, ev, role)
        g["depth"] = 0 if role == "main" else len(parents(imp))
        g["latest"] = False
        key = (int(src[imp["e"], 0]) // 1000, imp["dir"])
        out.append(g)
        used.add(key)

    add(senior_imp, senior_ev, "main")

    # кандидаты внутри main (любая глубина вложенности)
    inside = [(imp, ev) for imp, ev in alive if imp is not senior_imp
              and any(p is senior_imp for p in parents(imp))]

    # against — крупнейшая встречная
    against_cands = [(imp, ev) for imp, ev in inside if imp["dir"] != senior_imp["dir"]]
    if against_cands:
        imp, ev = max(against_cands, key=lambda x: abs(x[0]["p0"] - x[0]["p1"]))
        add(imp, ev, "against")

    # with — крупнейшая по тренду
    with_cands = [(imp, ev) for imp, ev in inside if imp["dir"] == senior_imp["dir"]]
    if with_cands:
        imp, ev = max(with_cands, key=lambda x: abs(x[0]["p0"] - x[0]["p1"]))
        add(imp, ev, "with")

    # свежая всегда: alive[-1], если её пары (t0, dir) ещё нет
    last_imp, last_ev = alive[-1]
    last_key = (int(src[last_imp["e"], 0]) // 1000, last_imp["dir"])
    if last_key not in used:
        role = "against" if last_imp["dir"] != senior_imp["dir"] else "with"
        in_main = any(imp is last_imp for imp, _ in inside)
        if not in_main or any(g["role"] == role for g in out):
            role = "fresh"
        add(last_imp, last_ev, role)

    # latest = True только у элемента, соответствующего alive[-1]
    for g in out:
        if (g["t0"], g["dir"]) == last_key:
            g["latest"] = True
            break

    return out


def latest_grid(c: np.ndarray, tf: str, k: int = 2, size_atr: float = 2.5,
                min_rel: float = 0.0, lookback: int | None = 300) -> dict | None:
    """Основная сетка ТФ (role == 'main')."""
    g = grids_for_tf(c, tf, k, size_atr, min_rel, lookback)
    return g[0] if g else None
