#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dal_backtest.py — проверка сетапа «OB внутри OTE» на истории.

ЧТО ПРОВЕРЯЕМ
    Формализованная версия алгоритма трейдера:
      1. Старший импульс — доминирующая дневная нога за 60 дней.
      2. Зона входа OTE 0.618–0.786 этого импульса.
      3. POI — ордер-блок (1h или 4h) попутного направления, пересекающий OTE.
      4. Вход лимитом по ближней границе зоны, стоп за дальнюю, цель = RR × риск.

ЧЕСТНОСТЬ РАСЧЁТА
    • Решение принимается на закрытии 4h-бара и использует ТОЛЬКО прошлые данные.
    • Свинги считаются подтверждёнными лишь через k баров после экстремума.
    • Исполнение на 5m. Если стоп и цель попали в один бар — засчитывается СТОП.
    • Одна позиция на инструмент, каждый ордер-блок торгуется один раз.

ПЛАЦЕБО
    Для каждой реальной сделки генерируется случайная с тем же направлением,
    той же дистанцией стопа и тем же RR, но в случайный момент времени.
    Если сетап не обыгрывает плацебо — «уровни» ничего не добавляют.

Запуск:
    python3 dal_backtest.py
    python3 dal_backtest.py --rr 1.5 2 3 --symbols BTCUSDT ETHUSDT
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt_fetch import fetch_tf                                 # noqa: E402
from dal_tools import swings, fib_grid                        # noqa: E402

UTC = dt.timezone.utc
HOUR = 3_600_000


# ───────────────────────────── данные ──────────────────────────────
def resample(a: np.ndarray, minutes: int) -> np.ndarray:
    step = minutes * 60_000
    b = (a[:, 0] // step * step).astype(np.int64)
    edges = np.nonzero(np.diff(b))[0] + 1
    st = np.concatenate([[0], edges])
    en = np.concatenate([edges, [len(a)]])
    out = np.empty((len(st), 6))
    for n, (s, e) in enumerate(zip(st, en)):
        out[n] = [b[s], a[s, 1], a[s:e, 2].max(), a[s:e, 3].min(), a[e - 1, 4], a[s:e, 5].sum()]
    return out


# ─────────────────── ордер-блоки со временем сигнала ────────────────
def ob_events(c: np.ndarray, tf_ms: int, k: int = 2, lookback: int = 25) -> list[dict]:
    """
    Ордер-блоки по слому структуры. Для каждого известно:
      t_sig — когда сигнал стал виден (свинг подтверждён, слом состоялся),
      t_mit — когда зона погашена (цена прошла её насквозь).
    Это позволяет в любой момент t взять только «живые» и уже видимые блоки.
    """
    hi, lo = swings(c, k)
    hi_conf = sorted((i + k, i) for i in hi)
    lo_conf = sorted((i + k, i) for i in lo)
    n = len(c)
    out, seen = [], set()
    ph = pl = 0
    last_hi = last_lo = None
    for i in range(n):
        while ph < len(hi_conf) and hi_conf[ph][0] <= i:
            last_hi = hi_conf[ph][1]; ph += 1
        while pl < len(lo_conf) and lo_conf[pl][0] <= i:
            last_lo = lo_conf[pl][1]; pl += 1

        for side, ref in (("up", last_hi), ("down", last_lo)):
            if ref is None:
                continue
            broke = c[i, 4] > c[ref, 2] if side == "up" else c[i, 4] < c[ref, 3]
            if not broke:
                continue
            j = i - 1
            lim = max(0, i - lookback)
            while j > lim and ((c[j, 4] >= c[j, 1]) if side == "up" else (c[j, 4] <= c[j, 1])):
                j -= 1
            ok = c[j, 4] < c[j, 1] if side == "up" else c[j, 4] > c[j, 1]
            if not ok:
                continue
            key = (side, round(c[j, 3], 4), round(c[j, 2], 4))
            if key in seen:
                continue
            seen.add(key)
            z_lo, z_hi = float(c[j, 3]), float(c[j, 2])
            # когда зона будет погашена
            if side == "up":
                bad = np.nonzero(c[i + 1:, 3] < z_lo)[0]
            else:
                bad = np.nonzero(c[i + 1:, 2] > z_hi)[0]
            t_mit = float(c[i + 1 + bad[0], 0]) if len(bad) else float("inf")
            out.append({"side": side, "lo": z_lo, "hi": z_hi,
                        # слом подтверждается закрытием бара, а не его открытием
                        "t_sig": float(c[i, 0]) + tf_ms, "t_mit": t_mit})
    return out


# ───────────────────────────── движок ──────────────────────────────
def run(sym: str, a5: np.ndarray, rr: float, max_hours: int, mode: str = "ob_ote",
        obtf: str = "1h4h", min_r_pct: float = 0.0015, max_r_pct: float = 0.03) -> list[dict]:
    """mode: ob_ote — ордер-блок внутри OTE (полный сетап)
              ob     — любой попутный ордер-блок, OTE игнорируем
              ote    — только зона OTE, ордер-блоки игнорируем"""
    c1h = resample(a5, 60)
    c4h = resample(a5, 240)
    c1d = resample(a5, 1440)
    SRC = {"1h4h": [(c1h, 60 * 60_000), (c4h, 4 * HOUR)],
           "1d":   [(c1d, 24 * HOUR)],
           "1d4h": [(c1d, 24 * HOUR), (c4h, 4 * HOUR)],
           "4h":   [(c4h, 4 * HOUR)]}[obtf]
    obs = [z for cc, tf in SRC for z in ob_events(cc, tf, 2)]

    t5, o5, h5, l5, c5 = a5[:, 0], a5[:, 1], a5[:, 2], a5[:, 3], a5[:, 4]
    trades: list[dict] = []
    used: set = set()
    busy_until = -1.0

    for j in range(30, len(c4h) - 1):
        t_close = c4h[j, 0] + 4 * HOUR          # решение принимается на закрытии бара
        if t_close <= busy_until:
            continue
        # дневные бары, закрытые строго раньше
        d = c1d[c1d[:, 0] + 24 * HOUR <= t_close]
        if len(d) < 25:
            continue
        fib = fib_grid(d[-60:], k=2, min_rel=0.05, pick="dominant", min_bars=2)
        if not fib:
            continue
        lo_ote, hi_ote = fib["ote"]
        want = fib["dir"]                        # торгуем ПО направлению импульса
        price = float(c4h[j, 4])

        if mode == "ote":
            z = {"side": want, "lo": lo_ote, "hi": hi_ote}
            if (z["lo"], z["hi"]) in used:
                continue
            if not (z["hi"] < price if want == "up" else z["lo"] > price):
                continue
        else:
            cand = [q for q in obs
                    if q["side"] == want and q["t_sig"] <= t_close < q["t_mit"]
                    and (q["lo"], q["hi"]) not in used
                    and (q["hi"] < price if want == "up" else q["lo"] > price)]
            if mode == "ob_ote":
                cand = [q for q in cand if q["hi"] >= lo_ote and q["lo"] <= hi_ote]
            if not cand:
                continue
            z = min(cand, key=lambda q: abs((q["hi"] if want == "up" else q["lo"]) - price))

        height = z["hi"] - z["lo"]
        buf = max(height * 0.10, price * 0.0005)
        if want == "up":
            entry, stop = z["hi"], z["lo"] - buf
        else:
            entry, stop = z["lo"], z["hi"] + buf
        R = abs(entry - stop)
        if not (price * min_r_pct <= R <= price * max_r_pct):
            continue
        target = entry + rr * R if want == "up" else entry - rr * R

        # ищем касание зоны на 5m в пределах окна жизни сетапа
        i0 = int(np.searchsorted(t5, t_close))
        i_end = int(np.searchsorted(t5, t_close + max_hours * HOUR))
        touch = None
        for i in range(i0, min(i_end, len(t5))):
            if (want == "up" and l5[i] <= entry) or (want == "down" and h5[i] >= entry):
                touch = i
                break
        if touch is None:
            continue

        # ведение позиции
        res, t_out = None, None
        i_lim = int(np.searchsorted(t5, t5[touch] + max_hours * HOUR))
        for i in range(touch, min(i_lim, len(t5))):
            if want == "up":
                if l5[i] <= stop:
                    res, t_out = -1.0, t5[i]; break        # стоп раньше тейка
                if h5[i] >= target:
                    res, t_out = rr, t5[i]; break
            else:
                if h5[i] >= stop:
                    res, t_out = -1.0, t5[i]; break
                if l5[i] <= target:
                    res, t_out = rr, t5[i]; break
        if res is None:
            i = min(i_lim, len(t5)) - 1
            res = (c5[i] - entry) / R * (1 if want == "up" else -1)
            t_out = t5[i]

        used.add((z["lo"], z["hi"]))
        busy_until = t_out
        how = "цель" if res >= rr - 1e-9 else ("стоп" if res <= -1 + 1e-9 else "тайм-аут")
        trades.append({"sym": sym, "dir": want, "t_in": float(t5[touch]), "t_out": float(t_out),
                       "entry": entry, "stop": stop, "target": target, "R": R,
                       "res": float(res), "how": how})
    return trades


def placebo(sym: str, a5: np.ndarray, real: list[dict], rr: float,
            max_hours: int, rng: np.random.Generator) -> list[float]:
    """Те же направления и дистанции, но вход в случайный момент."""
    t5, h5, l5, c5 = a5[:, 0], a5[:, 2], a5[:, 3], a5[:, 4]
    out = []
    for tr in real:
        i = int(rng.integers(100, len(t5) - 1))
        entry = float(c5[i]); R = tr["R"]
        up = tr["dir"] == "up"
        stop = entry - R if up else entry + R
        target = entry + rr * R if up else entry - rr * R
        i_lim = int(np.searchsorted(t5, t5[i] + max_hours * HOUR))
        res = None
        for q in range(i, min(i_lim, len(t5))):
            if up:
                if l5[q] <= stop: res = -1.0; break
                if h5[q] >= target: res = rr; break
            else:
                if h5[q] >= stop: res = -1.0; break
                if l5[q] <= target: res = rr; break
        if res is None:
            q = min(i_lim, len(t5)) - 1
            res = (c5[q] - entry) / R * (1 if up else -1)
        out.append(float(res))
    return out


# ───────────────────────────── отчёт ───────────────────────────────
def stats(rs: list[float]) -> dict:
    a = np.array(rs, dtype=float)
    if not len(a):
        return {"n": 0}
    eq = np.cumsum(a)
    dd = float((np.maximum.accumulate(eq) - eq).max()) if len(eq) else 0.0
    return {"n": len(a), "win": float((a > 0).mean() * 100), "mean": float(a.mean()),
            "sum": float(a.sum()), "dd": dd,
            "pf": float(a[a > 0].sum() / abs(a[a < 0].sum())) if (a < 0).any() else float("inf")}


def main() -> int:
    ap = argparse.ArgumentParser(description="Бэктест сетапа OB ∩ OTE")
    ap.add_argument("--symbols", nargs="+",
                    default=["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "XAUUSDT"])
    ap.add_argument("--rr", nargs="+", type=float, default=[1.5, 2.0, 3.0])
    ap.add_argument("--hours", type=int, default=96, help="максимум жизни сделки, часов")
    ap.add_argument("--placebo", type=int, default=30, help="сколько прогонов плацебо")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--mode", default="ob_ote", choices=["ob_ote", "ob", "ote"])
    ap.add_argument("--exec-tf", dest="exec_tf", default="5", choices=["5", "60"],
                    help="ТФ исполнения: 5 — 6 месяцев точно, 60 — 2 года грубее")
    ap.add_argument("--obtf", default="1h4h", choices=["1h4h", "1d", "1d4h", "4h"],
                    help="на каком ТФ размечаются зоны интереса")
    ap.add_argument("--boot", type=int, default=2000, help="бутстрэп для доверительного интервала")
    ap.add_argument("--fee", type=float, default=0.11,
                    help="издержки туда-обратно в %% от цены (комиссия + проскальзывание)")
    args = ap.parse_args()

    data = {s: fetch_tf(s, args.exec_tf, 760 if args.exec_tf == "60" else 185)
            for s in args.symbols}
    rng = np.random.default_rng(args.seed)
    g = lambda ms: dt.datetime.fromtimestamp(ms / 1000, UTC).strftime("%d.%m.%y")

    for s, a in data.items():
        print(f"{s}: {len(a):,} баров  {g(a[0,0])} → {g(a[-1,0])}")
    print()

    for rr in args.rr:
        allt: list[dict] = []
        for s, a in data.items():
            allt += run(s, a, rr, args.hours, args.mode, args.obtf)
        # издержки: входим лимитом, выходим по рынку; плюс проскальзывание
        for t in allt:
            t["cost"] = t["entry"] * args.fee / 100.0 / t["R"]
            t["gross"] = t["res"]
            t["res"] = t["res"] - t["cost"]
        rs = [t["res"] for t in allt]
        st = stats(rs)
        print("═" * 74)
        print(f"RR = {rr:g}   зоны с {args.obtf}   режим {args.mode}   (цель {rr:g}R, тайм-аут {args.hours} ч)")
        if not st["n"]:
            print("  сделок нет"); continue
        a_r = np.array(rs)
        bs = np.array([np.mean(rng.choice(a_r, len(a_r), replace=True))
                       for _ in range(args.boot)])
        lo_ci, hi_ci = np.percentile(bs, [2.5, 97.5])
        print(f"  сделок {st['n']:4d}   винрейт {st['win']:5.1f} %   "
              f"матожидание {st['mean']:+.3f} R   сумма {st['sum']:+7.1f} R   "
              f"просадка {st['dd']:5.1f} R   PF {st['pf']:.2f}")
        print(f"  95 % доверительный интервал матожидания: {lo_ci:+.3f} … {hi_ci:+.3f} R"
              f"   {'(ноль внутри — отличие от случайности не доказано)' if lo_ci < 0 < hi_ci else ''}")

        print("  по инструментам:")
        for s in args.symbols:
            sub = [t["res"] for t in allt if t["sym"] == s]
            if not sub:
                print(f"    {s:9s} сделок нет"); continue
            ss = stats(sub)
            print(f"    {s:9s} n={ss['n']:3d}  win {ss['win']:5.1f} %  "
                  f"E {ss['mean']:+.3f} R  сумма {ss['sum']:+6.1f} R")

        from collections import Counter
        cnt = Counter(t["how"] for t in allt)
        tot = sum(cnt.values())
        rp = np.array([t["R"] / t["entry"] * 100 for t in allt])
        cs = np.array([t["cost"] for t in allt])
        gross = np.mean([t["gross"] for t in allt])
        print(f"    размер стопа: медиана {np.median(rp):.2f} %% от цены "
              f"(квартили {np.percentile(rp,25):.2f} … {np.percentile(rp,75):.2f} %%)")
        print(f"    издержки {args.fee:g} %%: медиана {np.median(cs):.2f} R на сделку;  "
              f"до издержек E = {gross:+.3f} R → после {np.mean(rs):+.3f} R")
        print("    исходы: " + "  ".join(f"{k} {v} ({100*v/tot:.0f} %)" for k, v in cnt.most_common()))
        to = [t["res"] for t in allt if t["how"] == "тайм-аут"]
        if to:
            print(f"    вклад тайм-аутов: {np.sum(to):+.1f} R из {st['sum']:+.1f} R")
        longs = [t["res"] for t in allt if t["dir"] == "up"]
        shorts = [t["res"] for t in allt if t["dir"] == "down"]
        for nm, sub in (("лонги", longs), ("шорты", shorts)):
            if sub:
                ss = stats(sub)
                print(f"    {nm:9s} n={ss['n']:3d}  win {ss['win']:5.1f} %  E {ss['mean']:+.3f} R")

        # плацебо
        means = []
        for _ in range(args.placebo):
            pr = []
            for s, a in data.items():
                pr += placebo(s, a, [t for t in allt if t["sym"] == s], rr, args.hours, rng)
            if pr:
                means.append(float(np.mean(pr)))
        if means:
            m = np.array(means)
            better = float((m >= st["mean"]).mean() * 100)
            print(f"  плацебо ({args.placebo} прогонов): E = {m.mean():+.3f} R "
                  f"(разброс {m.min():+.3f} … {m.max():+.3f})")
            print(f"  доля прогонов плацебо не хуже сетапа: {better:.1f} %  "
                  f"→ {'значимо' if better < 5 else 'НЕ значимо'}")
    print("═" * 74)
    return 0


if __name__ == "__main__":
    sys.exit(main())
