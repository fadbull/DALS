#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dal_structure.py — структура движения цены по методичке «Структура».

    Свинги      фрактал: k свечей слева и справа (5-свечный при k=2;
                основная структура k=5, внутренняя k=2 — как в KandlView).
    HH/HL/LH/LL зигзаг по свингам, метка относительно предыдущего свинга
                того же типа.
    BOS         уровень, пробой которого закрытием ломает структуру:
                в росте — минимум, из которого поставлен последний хай;
                в падении — максимум, из которого поставлен последний лой.
    Confirm     предыдущий экстремум; пробой закрытием подтверждает тренд,
                после чего BOS переносится на начало нового импульса.
    SMS         «подозрение на слом»: в росте новый хай не обновил Confirm
                (LH). Лой, из которого цена не смогла обновить хай, —
                слабый лой: он становится уровнем слома, а прежний BOS
                при развороте — Confirm нового тренда.
    Shift       ранний слом на текущей ноге: свеча, снявшая лой предыдущей
                свечи, после которой поставлен хай ноги; её лой — Shift
                (для роста зеркально).
    Зона        положение цены в текущем импульсе BOS → экстремум:
                до 0.5 / OTE 0.5–0.786 / глубже 0.786.
    Трендовые   глобальная — по структурным экстремумам, из которых
                обновлялась структура; опорная — по экстремумам
                коррекционной «ёлочки» (внутренняя структура), которые
                обновили следующий экстремум; фиксируется её пробой.

Всё причинно: свинг становится известен через k баров, уровни
пересчитываются только по уже закрытым свечам.
"""

from __future__ import annotations

import numpy as np

from dal_fibdiv import atr


def pivots(c: np.ndarray, k: int):
    """Индексы фрактальных хаёв и лоёв (строго выше/ниже k слева, не ниже справа).
    k == RULE33 — структурные вершины по правилу «3 + 3»."""
    if k == RULE33:
        return pivots_33(c, lesson3=True)[:2]
    n = len(c)
    hs, ls = [], []
    h, l = c[:, 2], c[:, 3]
    for i in range(k, n - k):
        if h[i] > h[i - k:i].max() and h[i] >= h[i + 1:i + k + 1].max():
            hs.append(i)
        if l[i] < l[i - k:i].min() and l[i] <= l[i + 1:i + k + 1].min():
            ls.append(i)
    return hs, ls


# ── правило «3 + 3» (урок «Структура движения цены», ч.1); код — Nemotron, см. .nemotron/
RULE33 = 33

def pivots_33(c, n_counter: int = 3, lesson3: bool = False):
    """Вершины «3 + n»: n_counter = 3 — структура (урок «Структура»), 2 — вершины для зон интереса (урок POI).
    lesson3=False — старое правило (бит-в-бит совместимо); lesson3=True — правило урока 3 (раздел 1.1)."""
    n = len(c)
    if n == 0:
        return [], [], {}
    O = c[:, 1]
    H = c[:, 2]
    L = c[:, 3]
    C = c[:, 4]

    hs = []
    ls = []
    known = {}

    def reset_state():
        return {
            'count': 0,
            'prev_o': None,
            'prev_c': None,
            'block': None,
            'base': None
        }

    def step(i, d, st):
        o, cl = O[i], C[i]
        is_red = cl < o
        is_green = cl > o
        if not lesson3:
            # старая логика — бит в бит
            if d == -1:
                if not is_red:
                    if st['count'] > 0 and st['block'] is not None:
                        st['count'] = 0
                        st['block'] = None
                        return False
                    if st['count'] > 0:
                        body_low = min(o, cl)
                        st['block'] = body_low if st['block'] is None else min(st['block'], body_low)
                    return False
                if st['count'] == 0:
                    st['count'] = 1
                    st['prev_o'] = o
                    st['prev_c'] = cl
                    st['block'] = None
                    return False
                if o < st['prev_o'] and cl < st['prev_c'] and (st['block'] is None or cl < st['block']):
                    st['count'] += 1
                    st['prev_o'] = o
                    st['prev_c'] = cl
                    st['block'] = None
                    return st['count'] >= n_counter
                return False
            else:
                if not is_green:
                    if st['count'] > 0 and st['block'] is not None:
                        st['count'] = 0
                        st['block'] = None
                        return False
                    if st['count'] > 0:
                        body_high = max(o, cl)
                        st['block'] = body_high if st['block'] is None else max(st['block'], body_high)
                    return False
                if st['count'] == 0:
                    st['count'] = 1
                    st['prev_o'] = o
                    st['prev_c'] = cl
                    st['block'] = None
                    return False
                if o > st['prev_o'] and cl > st['prev_c'] and (st['block'] is None or cl > st['block']):
                    st['count'] += 1
                    st['prev_o'] = o
                    st['prev_c'] = cl
                    st['block'] = None
                    return st['count'] >= n_counter
                return False
        # lesson3 == True — правило урока 3 (раздел 1.1)
        if d == 1:  # серия вверх — зелёные свечи
            if not is_green:
                # встречная свеча
                if st['count'] > 0:
                    body_low = min(o, cl)
                    if body_low < st['base']:
                        st['count'] = 0
                        st['block'] = None
                        st['base'] = None
                    else:
                        body_high = max(o, cl)
                        st['block'] = body_high if st['block'] is None else max(st['block'], body_high)
                return False
            # зелёная свеча
            if st['count'] == 0:
                st['count'] = 1
                st['prev_c'] = cl
                st['base'] = min(o, cl)
                st['block'] = None
                return False
            body_low = min(o, cl)
            if body_low < st['base']:
                # тело ниже базы — серия начинается заново с этой свечи
                st['count'] = 1
                st['prev_c'] = cl
                st['base'] = body_low
                st['block'] = None
                return False
            if cl > st['prev_c'] and (st['block'] is None or cl > st['block']):
                st['count'] += 1
                st['prev_c'] = cl
                st['block'] = None
                return st['count'] >= n_counter
            return False
        else:  # d == -1, серия вниз — красные свечи
            if not is_red:
                # встречная свеча
                if st['count'] > 0:
                    body_high = max(o, cl)
                    if body_high > st['base']:
                        st['count'] = 0
                        st['block'] = None
                        st['base'] = None
                    else:
                        body_low = min(o, cl)
                        st['block'] = body_low if st['block'] is None else min(st['block'], body_low)
                return False
            # красная свеча
            if st['count'] == 0:
                st['count'] = 1
                st['prev_c'] = cl
                st['base'] = max(o, cl)
                st['block'] = None
                return False
            body_high = max(o, cl)
            if body_high > st['base']:
                # тело выше базы — серия начинается заново с этой свечи
                st['count'] = 1
                st['prev_c'] = cl
                st['base'] = body_high
                st['block'] = None
                return False
            if cl < st['prev_c'] and (st['block'] is None or cl < st['block']):
                st['count'] += 1
                st['prev_c'] = cl
                st['block'] = None
                return st['count'] >= n_counter
            return False

    def _ext(a, b, d):
        if a > b:
            return -1
        seg = H[a:b + 1] if d > 0 else L[a:b + 1]
        return a + int(np.argmax(seg) if d > 0 else np.argmin(seg))

    state = 'start'
    cand_h = -1
    cand_l = -1
    st_down = {}
    st_up = {}

    for i in range(n):
        o, h, l, cl = O[i], H[i], L[i], C[i]

        if state == 'start':
            cand_h = i
            cand_l = i
            st_down = reset_state()
            st_up = reset_state()
            state = 'both'
            continue

        if state == 'both':
            if h > H[cand_h]:
                cand_h = i
                st_down = reset_state()
            if l < L[cand_l]:
                cand_l = i
                st_up = reset_state()

            if step(i, -1, st_down):
                hs.append(cand_h)
                known[cand_h] = i
                state = 'find_low'
                cand_l = _ext(cand_h + 1, i, -1)   # минимум между хаем и подтверждением
                st_up = reset_state()
            elif step(i, +1, st_up):
                ls.append(cand_l)
                known[cand_l] = i
                state = 'find_high'
                cand_h = _ext(cand_l + 1, i, +1)   # максимум между лоем и подтверждением
                st_down = reset_state()

        elif state == 'find_low':
            if cand_l == -1:
                cand_l = i
                st_up = reset_state()
            elif l < L[cand_l]:
                cand_l = i
                st_up = reset_state()
            if step(i, +1, st_up):
                ls.append(cand_l)
                known[cand_l] = i
                state = 'find_high'
                cand_h = _ext(cand_l + 1, i, +1)   # максимум между лоем и подтверждением
                st_down = reset_state()

        elif state == 'find_high':
            if cand_h == -1:
                cand_h = i
                st_down = reset_state()
            elif h > H[cand_h]:
                cand_h = i
                st_down = reset_state()
            if step(i, -1, st_down):
                hs.append(cand_h)
                known[cand_h] = i
                state = 'find_low'
                cand_l = _ext(cand_h + 1, i, -1)   # минимум между хаем и подтверждением
                st_up = reset_state()

    return hs, ls, known


def _pivots_with_known(c, k):
    if k == RULE33:
        return pivots_33(c, lesson3=True)
    hs, ls = pivots(c, k)
    return hs, ls, {i: i + k for i in sorted(hs + ls)}


def pivot_known(c, k):
    return _pivots_with_known(c, k)[2]


def zigzag(c: np.ndarray, k: int, upto: int | None = None) -> list[dict]:
    """Чередующиеся свинги с метками HH/LH/HL/LL. upto — последний известный бар."""
    hs, ls, known = _pivots_with_known(c, k)
    return _zigzag_with_pivots(c, hs, ls, known, upto)


def _zigzag_with_pivots(c, hs, ls, known, upto):
    n = len(c) if upto is None else upto + 1
    pts = [(i, "H") for i in hs if known[i] < n] + [(i, "L") for i in ls if known[i] < n]
    pts.sort(key=lambda x: (x[0], 0 if x[1] == "L" else 1))
    zz: list[dict] = []
    for i, t in pts:
        p = float(c[i, 2] if t == "H" else c[i, 3])
        if zz and zz[-1]["type"] == t:
            if (t == "H" and p > zz[-1]["p"]) or (t == "L" and p < zz[-1]["p"]):
                zz[-1] = {"i": i, "type": t, "p": p}
            continue
        zz.append({"i": i, "type": t, "p": p})
    last = {"H": None, "L": None}
    for z in zz:
        prev = last[z["type"]]
        if z["type"] == "H":
            z["label"] = "HH" if prev is None or z["p"] > prev else "LH"
        else:
            z["label"] = "LL" if prev is None or z["p"] < prev else "HL"
        last[z["type"]] = z["p"]
    return zz


def analyze(c: np.ndarray, k: int = 5) -> dict:
    """Пробег по барам: тренд, BOS/Confirm, события сломов, SMS."""
    hs, ls, known = _pivots_with_known(c, k)
    return _analyze_with_pivots(c, k, hs, ls, known)


def _analyze_with_pivots(c, k, hs, ls, known) -> dict:
    n = len(c)
    hset, lset = set(hs), set(ls)
    h, l, cl = c[:, 2], c[:, 3], c[:, 4]

    trend = 0
    bos = conf = None          # {"p", "i"}
    weak = None                # слабый экстремум при SMS
    ref = 0                    # с какого бара ищем начало текущего импульса
    lastH = lastL = None       # последние подтверждённые свинги
    events, sms = [], []

    def lvl(i, p):
        return {"i": int(i), "p": float(p)}

    by_t: dict[int, list[int]] = {}
    for i, tk in known.items():
        by_t.setdefault(tk, []).append(i)

    def struct_ext(a: int, b: int, t: int, low: bool) -> dict | None:
        """Крайняя (min low / max high) вершина с индексом в (a, b], известная к бару t, или None."""
        cand = ls if low else hs
        best_i = None
        best_p = None
        for i in cand:
            if a < i <= b and known.get(i, n) <= t:
                if k != RULE33 and i < k:
                    continue
                p = l[i] if low else h[i]
                if best_i is None or (p < best_p if low else p > best_p):
                    best_i, best_p = i, p
        return lvl(best_i, best_p) if best_i is not None else None

    for t in range(n):
        for i in sorted(by_t.get(t, ())):        # свинги, ставшие известны на баре t
            if i >= (0 if k == RULE33 else k):
                if i in hset:
                    lastH = lvl(i, h[i])
                    if trend == 1:
                        if conf is None:
                            if i > ref:
                                conf = lastH
                                ext = struct_ext(ref, i, t, True)
                                if ext is not None:
                                    bos = ext
                        elif lastH["p"] < conf["p"] and lastL and lastL["i"] > conf["i"] and weak is None:
                            weak = lastL                # SMS: лой, из которого не обновили хай
                            sms.append({"i": lastH["i"], "t_known": t, "dir": "up",
                                        "weak": lastL, "conf": conf})
                if i in lset:
                    lastL = lvl(i, l[i])
                    if trend == -1:
                        if conf is None:
                            if i > ref:
                                conf = lastL
                                ext = struct_ext(ref, i, t, False)
                                if ext is not None:
                                    bos = ext
                        elif lastL["p"] > conf["p"] and lastH and lastH["i"] > conf["i"] and weak is None:
                            weak = lastH
                            sms.append({"i": lastL["i"], "t_known": t, "dir": "down",
                                        "weak": lastH, "conf": conf})

        x = cl[t]
        if trend == 0:
            if lastH and lastL:
                if x > lastH["p"]:
                    trend, ref = 1, lastH["i"]
                    j = lastL["i"]
                    bos, conf = lvl(j, l[j]), None
                    events.append({"type": "BOS", "dir": "up", "from": lastH, "t": t, "init": True})
                elif x < lastL["p"]:
                    trend, ref = -1, lastL["i"]
                    j = lastH["i"]
                    bos, conf = lvl(j, h[j]), None
                    events.append({"type": "BOS", "dir": "down", "from": lastL, "t": t, "init": True})
            continue

        d = trend
        # закрытие за слабой вершиной (если она ближе BoS) — SMS, возможный фейк (урок 2);
        # разворот тренда — только закрытие за BoS
        use_weak = weak is not None and (bos is None or (weak["p"] - bos["p"]) * d > 0)
        brk_level = weak if use_weak else bos
        if conf is not None and (x - conf["p"]) * d > 0:
            events.append({"type": "Confirm", "dir": "up" if d > 0 else "down", "from": conf, "t": t})
            # BoS переезжает только на подтверждённую вершину отката (урок 3); нет её — остаётся
            ext = struct_ext(conf["i"], t, t, d > 0)
            if ext is not None:
                bos = ext
            ref, conf, weak = conf["i"], None, None
        elif brk_level is not None and (x - brk_level["p"]) * d < 0:
            if use_weak and (x - bos["p"]) * d >= 0:     # за слабой, но не за BoS — только SMS
                events.append({"type": "SMS", "dir": "down" if d > 0 else "up", "from": weak, "t": t})
                weak = None
            else:
                events.append({"type": "BOS", "dir": "down" if d > 0 else "up",
                               "from": bos, "t": t, "sms": False})
                trend = -d
                # начало нового импульса — экстремум между уровнем слома и текущим баром
                a = conf["i"] if conf else ref
                ext = struct_ext(a - 1, t, t, trend > 0)
                if ext is not None:
                    bos = ext
                else:
                    seg = slice(a, t + 1)
                    j = seg.start + int(np.argmax(h[seg]) if trend < 0 else np.argmin(l[seg]))
                    bos = lvl(j, h[j] if trend < 0 else l[j])
                conf = None
                ref, weak = max(bos["i"] - 1, 0), None

    return {"trend": trend, "bos": bos, "conf": conf, "weak": weak,
            "events": events, "sms": sms}


def running_extreme(c: np.ndarray, start: int, d: int):
    seg = c[start:]
    if not len(seg):
        return None
    j = start + int(np.argmax(seg[:, 2]) if d > 0 else np.argmin(seg[:, 3]))
    return {"i": j, "p": float(c[j, 2] if d > 0 else c[j, 3])}


def shift_level(c: np.ndarray, zz: list[dict]) -> dict | None:
    """Shift текущей ноги (методичка 5.2)."""
    if not zz:
        return None
    p = zz[-1]
    d = 1 if p["type"] == "L" else -1          # нога от последнего лоя — вверх
    ext = running_extreme(c, p["i"] + 1, d) if p["i"] + 1 < len(c) else None
    if ext is None:
        return None
    hx = ext["i"]
    j = None
    for q in range(hx, p["i"], -1):
        if d > 0 and c[q, 3] < c[q - 1, 3]:
            j = q
            break
        if d < 0 and c[q, 2] > c[q - 1, 2]:
            j = q
            break
    if j is None:
        return None
    level = float(c[j, 3] if d > 0 else c[j, 2])
    brk = None
    for q in range(hx + 1, len(c)):
        if (d > 0 and c[q, 4] < level) or (d < 0 and c[q, 4] > level):
            brk = q
            break
    return {"i": j, "p": level, "dir": "down" if d > 0 else "up", "ext": ext, "break": brk}


def _line(a: dict, b: dict):
    s = (b["p"] - a["p"]) / (b["i"] - a["i"])
    return lambda i: a["p"] + s * (i - a["i"])


def trendlines(c: np.ndarray, zz: list[dict], trend: int, k_int: int = 2) -> list[dict]:
    """Глобальная трендовая и опорная коррекционной «ёлочки»."""
    out = []
    n = len(c)
    # глобальная: в падении — хаи, после которых обновлялся лой; в росте — зеркально
    if trend != 0:
        want = "H" if trend < 0 else "L"
        piv = []
        for a, b in zip(zz, zz[1:]):
            # a — экстремум, из которого следующий свинг обновил структуру
            if a["type"] == want and b["label"] == ("LL" if trend < 0 else "HH"):
                piv.append(a)
        if len(piv) >= 2:
            a, b = piv[-2], piv[-1]
            if (trend < 0 and b["p"] < a["p"]) or (trend > 0 and b["p"] > a["p"]):
                out.append(_finish(c, a, b, "global", trend))
    # опорная коррекции: внутренняя структура после последнего экстремума тренда
    if trend != 0 and zz:
        # коррекция начинается от последнего экстремума тренда (LL в падении, HH в росте)
        start_pts = [z for z in zz if z["label"] == ("LL" if trend < 0 else "HH")]
        if start_pts:
            s0 = start_pts[-1]["i"]
            iz = [z for z in zigzag(c, k_int) if z["i"] >= s0]
            # коррекция против тренда: в падении — растущая «ёлочка» по лоям,
            # которые дали новый хай; в росте — по хаям, которые дали новый лой
            want = "L" if trend < 0 else "H"
            piv = []
            for a, b in zip(iz, iz[1:]):
                if a["type"] == want and b["label"] == ("HH" if trend < 0 else "LL"):
                    piv.append(a)
            if len(piv) >= 2:
                a, b = piv[-2], piv[-1]
                if (trend < 0 and b["p"] > a["p"]) or (trend > 0 and b["p"] < a["p"]):
                    out.append(_finish(c, a, b, "support", -trend))
    return out


def channel_lines(c: np.ndarray, k: int = 2, max_back: int = 6, max_age: int = 60) -> list[dict]:
    """Трендовый канал: линия снизу по лоям и линия сверху по хаям.

    Для каждой стороны конечная точка b — последний свинг (фрактал k). Начальная a —
    один из предыдущих max_back свингов той же стороны, такой, что ни одно закрытие
    между a и b не пересекает линию. Из подходящих берётся линия с наибольшим числом
    касаний (свинги в пределах 0.2 ATR от линии), при равенстве — самая длинная.
    Приоритет — свингам, которые обновили структуру (лой перед новым хаем и хай перед
    новым лоем, методичка «Вход МТФ», модель №3): они дают +1 к счёту.
    Наклон любой: в росте нижняя линия — поддержка, в падении верхняя — сопротивление,
    вторая линия — граница канала. Пробой — первое закрытие за линией после b;
    пробитая линия показывается ещё max_age свечей.
    """
    hs, ls = pivots(c, k)
    n = len(c)
    if n < 20:
        return []
    a_ = float(np.median(atr(c)[-200:]))
    tol = 0.2 * a_
    out = []
    for kind, mine, other, col in (("lower", ls, hs, 3), ("upper", hs, ls, 2)):
        if len(mine) < 2:
            continue
        lower = kind == "lower"

        def qualified(i):
            nxt = [j for j in other if j > i]
            prv = [j for j in other if j < i]
            if not nxt or not prv:
                return False
            return c[nxt[0], 2] > c[prv[-1], 2] if lower else c[nxt[0], 3] < c[prv[-1], 3]

        b = mine[-1]
        pb = float(c[b, col])
        best = None
        for a in mine[-1 - max_back:-1]:
            if b - a < 5:                                   # слишком короткая — не канал
                continue
            pa = float(c[a, col])
            sl = (pb - pa) / (b - a)
            f = lambda q: pa + sl * (q - a)                           # noqa: E731
            seg = range(a + 1, b)
            if any((c[q, 4] < f(q) - tol) if lower else (c[q, 4] > f(q) + tol) for q in seg):
                continue
            touch = [m for m in mine if a <= m <= b and abs(c[m, col] - f(m)) <= tol]
            score = len(touch) + sum(qualified(m) for m in (a, b))
            key = (score, b - a)
            if best is None or key > best[0]:
                best = (key, a, pa, sl, len(touch))
        if best is None:
            continue
        _, a, pa, sl, nt = best
        brk = None
        for q in range(b + 1, n):
            y = pa + sl * (q - a)
            if (lower and c[q, 4] < y - tol) or (not lower and c[q, 4] > y + tol):
                brk = q
                break
        if brk is not None and n - 1 - brk > max_age:
            continue
        end = brk if brk is not None else n - 1
        out.append({"kind": kind, "i0": a, "p0": pa, "i1": b, "p1": pb, "touches": nt,
                    "break": brk, "i_end": end, "p_end": pa + sl * (end - a)})
    return out

def _finish(c, a, b, kind, d):
    """Линия a→b; пробой — первое закрытие по другую сторону после b."""
    f = _line(a, b)
    brk = None
    for q in range(b["i"] + 1, len(c)):
        y = f(q)
        if (d < 0 and c[q, 4] > y) or (d > 0 and c[q, 4] < y):
            brk = q
            break
    end = brk if brk is not None else len(c) - 1
    return {"kind": kind, "a": a, "b": b, "break": brk,
            "p_end": float(f(end)), "i_end": end, "slope": (b["p"] - a["p"]) / (b["i"] - a["i"])}


def zone_of(trend: int, bos: dict | None, ext: dict | None, price: float) -> dict | None:
    if not trend or not bos or not ext:
        return None
    hi, lo = (ext["p"], bos["p"]) if trend > 0 else (bos["p"], ext["p"])
    if hi <= lo:
        return None
    r = (hi - price) / (hi - lo) if trend > 0 else (price - lo) / (hi - lo)
    if r < 0.5:
        name = "до 0.5"
    elif r <= 0.786:
        name = "OTE"
    elif r <= 1:
        name = "глубже 0.786"
    else:
        name = "за BOS"
    return {"retr": round(float(r), 3), "name": name, "hi": hi, "lo": lo}


def _weak_alive(c: np.ndarray, weak: dict | None, trend: int) -> dict | None:
    """Слабый хай/лой (SMS) — цель под снятие. Если после него цена уже зашла за
    уровень хотя бы тенью, цель отработана: на графике её не показываем."""
    if weak is None or not trend:
        return None
    seg = c[weak["i"] + 1:]
    if not len(seg):
        return weak
    taken = seg[:, 2].max() > weak["p"] if trend < 0 else seg[:, 3].min() < weak["p"]
    return None if taken else weak


def build_structure(c: np.ndarray, k: int = 5, k_int: int = 2, keep: int = 80,
                    c_in: np.ndarray | None = None) -> dict:
    """Структура одного ТФ в формате для дашборда (время — в секундах).
    c_in — свечи младшего ТФ: inBoS считается по его структуре со свингом k (15м → 5м);
    без c_in — по этому же ТФ со свингом k_int."""
    w = 3 if k == RULE33 else k                     # RULE33 — метка режима «3 + 3», а не ширина окна
    if len(c) < 2 * w + 5:
        return {}
    c = c[:-1] if len(c) > 2 * w + 5 else c        # только закрытые свечи
    T = lambda i: int(c[int(i), 0]) // 1000       # noqa: E731
    hs, ls, known = _pivots_with_known(c, k)
    zz = _zigzag_with_pivots(c, hs, ls, known, None)
    an = _analyze_with_pivots(c, k, hs, ls, known)
    trend = an["trend"]
    ext = None
    if trend and an["bos"]:
        ext = running_extreme(c, an["bos"]["i"], trend)
    price = float(c[-1, 4])

    def P(x):
        return None if x is None else {"t": T(x["i"]), "p": x["p"]}

    sh = shift_level(c, zz)
    tls = trendlines(c, zz, trend, k_int)
    # внутренняя структура = структура младшего ТФ (дневка из 4ч, 4ч из 1ч, … 5м из 1м)
    end = c[-1, 0] + (c[-1, 0] - c[-2, 0])              # конец последней закрытой свечи c
    zsrc = c if c_in is None else c_in[:-1][(c_in[:-1, 0] >= c[0, 0]) & (c_in[:-1, 0] < end)]
    izz = zigzag(zsrc, k_int if c_in is None else k) if len(zsrc) >= 5 else []
    Tz = lambda i: int(zsrc[int(i), 0]) // 1000         # noqa: E731
    chan = channel_lines(c)

    # Внутренняя структура
    # внутренняя структура — только внутри текущего отката от внешнего экстремума B
    # (урок 3, 2.2); по всему ряду внутренний Confirm уходит к внешнему BoS
    s0 = ext["i"] if ext else 0
    if c_in is not None:
        # закрытые свечи младшего ТФ от внешнего экстремума B до конца последней закрытой свечи c
        ci = c_in[:-1]
        ci = ci[(ci[:, 0] >= c[s0, 0]) & (ci[:, 0] < end)]
        k_in, Ti = k, (lambda i: int(ci[int(i), 0]) // 1000)
    else:
        ci, k_in, Ti = c[s0:], k_int, (lambda i: T(int(i) + s0))
    an_in = analyze(ci, k_in) if len(ci) >= 5 else {"trend": 0, "bos": None, "events": []}
    trend_in = an_in["trend"]
    inbos = None
    if trend and trend_in and trend_in != trend and an_in["bos"]:
        inbos = {"t": Ti(an_in["bos"]["i"]), "p": an_in["bos"]["p"]}

    in_breaks = []
    if trend:
        target_dir = "up" if trend > 0 else "down"
        # слом inBoS — только после того, как внутренний тренд побывал против внешнего
        # (первый BOS, запускающий внутренний тренд с нуля, — не слом отката)
        brks = [e for e in an_in["events"] if e["type"] == "BOS"]
        ok = [e for j, e in enumerate(brks) if e["dir"] == target_dir and any(b["dir"] != target_dir for b in brks[:j])]
        for e in ok[-3:]:
            in_breaks.append({
                    "type": e["type"],
                    "dir": e["dir"],
                    "t0": Ti(e["from"]["i"]),
                    "p": e["from"]["p"],
                    "t1": Ti(e["t"]),
                    "sms": bool(e.get("sms"))
                })

    shift = None
    if sh is not None:
        shift = {
            "t": T(sh["i"]),
            "p": sh["p"],
            "dir": sh["dir"],
            "t_break": None if sh["break"] is None else T(sh["break"]),
            "p_ext": sh["ext"]["p"],
            "t_ext": T(sh["ext"]["i"])
        }

    return {
        "channel": [{"kind": t["kind"], "t0": T(t["i0"]), "p0": t["p0"], "t1": T(t["i1"]), "p1": t["p1"],
                     "touches": t["touches"], "t_end": T(t["i_end"]), "p_end": t["p_end"],
                     "t_break": None if t["break"] is None else T(t["break"])} for t in chan],
        "trend": trend,
        "points": [{"t": T(z["i"]), "p": z["p"], "type": z["type"], "label": z["label"]} for z in zz[-keep:]],
        "internal": [{"t": Tz(z["i"]), "p": z["p"], "type": z["type"], "label": z["label"]}
                     for z in izz[-keep:]],
        "events": [{"type": e["type"], "dir": e["dir"], "t0": T(e["from"]["i"]), "p": e["from"]["p"],
                    "t1": T(e["t"]), "sms": bool(e.get("sms")), "init": bool(e.get("init"))}
                   for e in an["events"][-40:]],
        "bos": P(an["bos"]), "conf": P(an["conf"]), "weak": P(_weak_alive(c, an["weak"], trend)),
        "sms": [{"t": T(s["i"]), "dir": s["dir"], "weak": P(s["weak"])} for s in an["sms"][-10:]],
        "ext": P(ext),
        "shift": shift,
        "zone": zone_of(trend, an["bos"], ext, price),
        "trendlines": [{"kind": t["kind"], "t0": T(t["a"]["i"]), "p0": t["a"]["p"],
                        "t1": T(t["b"]["i"]), "p1": t["b"]["p"],
                        "t_end": T(t["i_end"]), "p_end": t["p_end"],
                        "t_break": None if t["break"] is None else T(t["break"])} for t in tls],
        "inbos": inbos,
        "in_breaks": in_breaks,
    }
