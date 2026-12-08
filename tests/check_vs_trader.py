#!/usr/bin/env python3
"""
Сверка FibDiv, FVG и структуры с разметкой трейдера, снятой со скриншотов
(outputs/extract/batch_*.json → tests/trader_markup.json).

Для каждого скриншота данные режутся на момент снимка — никакого заглядывания
вперёд. Допуски учитывают, что трейдер рисует от руки, а цены рамок сняты
с картинки по пикселям.

    python3 tests/check_vs_trader.py [--k 5]
"""
import datetime as dt
import json
import os
import re
import sys
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, HERE)
from dal_tools import resample_ohlc  # noqa: E402
from dal_fibdiv import find_impulses, evaluate, grids_for_tf, grid_levels  # noqa: E402
from dal_fvg import find_fvgs  # noqa: E402
from dal_structure import zigzag  # noqa: E402

UTC = dt.timezone.utc
TFMIN = {"1": 1, "3": 3, "5": 5, "15": 15, "30": 30, "60": 60, "240": 240, "1440": 1440}
FVG_TF = {"5m": 5, "15m": 15, "30m": 30, "1h": 60, "4h": 240, "1D": 1440, "D": 1440}
FIB_TF = {"5m": 5, "15m": 15, "1h": 60, "4h": 240, "1D": 1440}
LOOK = {5: 576, 15: 288, 30: 288, 60: 240, 240: 180, 1440: 120}
_cache = {}


def ms(s):
    return int(dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=UTC).timestamp() * 1000)


def base(sym):
    """1m (с 12.10) и 5m (апр–окт) + дневки Bybit."""
    if sym in _cache:
        return _cache[sym]
    k1 = np.load(os.path.join(HERE, "dal_cache", f"{sym}_1m.npz"))["k"]
    k5 = np.load(os.path.join(HERE, "dal_cache", f"{sym}_5m.npz"))["k"]
    r5 = resample_ohlc(k1, 5)
    k5 = np.vstack([k5[k5[:, 0] < r5[0, 0]], r5])
    path = f"/tmp/daily_{sym}.json"
    if not os.path.exists(path):
        from dal_levels import fetch_daily
        json.dump(fetch_daily(sym, 400), open(path, "w"))
    d = json.load(open(path))
    kd = np.array([[x["time"] * 1000, x["open"], x["high"], x["low"], x["close"], 0] for x in d], float)
    _cache[sym] = (k1, k5, kd)
    return _cache[sym]


def series(sym, minutes, cut):
    """Закрытые свечи ТФ на момент cut."""
    k1, k5, kd = base(sym)
    if minutes == 1440:
        c = kd[kd[:, 0] < cut]
        return c[:-1] if len(c) and c[-1, 0] + 86_400_000 > cut else c
    src = k1 if minutes < 5 else k5
    src = src[src[:, 0] < cut]
    c = src if minutes in (1, 5) else resample_ohlc(src, minutes)
    if len(c) and c[-1, 0] + minutes * 60_000 > cut:
        c = c[:-1]
    return c


def norm_key(s):
    s = str(s).replace(",", ".").strip()
    s = {"0.79": "0.786", "0.70": "0.705", "-0.62": "-0.618", "0.62": "0.618"}.get(s, s)
    try:
        return f"{float(s):g}"
    except ValueError:
        return None


def shot_time(a):
    if a.get("shot_utc"):
        return ms(a["shot_utc"])
    m = re.search(r"(\d{1,2})\.(\d{2})", a["file"])
    if not m:
        return None
    return ms(f"2026-{int(m.group(2)):02d}-{int(m.group(1)):02d} 12:00")


# ───────────────────────────── FibDiv ─────────────────────────────
def check_fib(a, sym, cut, rows):
    groups = defaultdict(list)
    for f in a["fib"]:
        key = norm_key(f.get("level"))
        if key is None or f.get("price") is None:
            continue
        g = f.get("grid") or (f.get("tf") or "").lower() or "?"
        groups[g].append((key, float(f["price"])))
    if not groups:
        return
    cands = []
    for tf, m in FIB_TF.items():
        c = series(sym, m, cut)
        if len(c) < 30:
            continue
        src = c[-LOOK[m]:]
        shown = {(g["t0"], g["dir"]): g["role"] for g in grids_for_tf(c, tf, lookback=LOOK[m])}
        for imp in find_impulses(src, 2, 2.5):
            ev = evaluate(src, imp)
            t0 = int(src[imp["e"], 0]) // 1000
            cands.append({"tf": tf, "lv": ev["levels"], "alive": ev["alive"],
                          "role": shown.get((t0, imp["dir"])), "p0": imp["p0"], "p1": imp["p1"]})
    for g, lv in groups.items():
        lv = list({k: p for k, p in lv}.items())
        best = shown_best = None
        for cd in cands:
            errs = [abs(cd["lv"][k] - p) / p for k, p in lv if k in cd["lv"]]
            if not errs:
                continue
            e = float(np.median(errs))
            if best is None or e < best[0]:
                best = (e, cd)
            if cd["role"] and (shown_best is None or e < shown_best[0]):
                shown_best = (e, cd)
        rows.append({"file": a["file"], "grid": g, "n": len(lv),
                     "best": best[0] if best else None, "best_tf": best[1]["tf"] if best else None,
                     "best_role": best[1]["role"] if best else None,
                     "best_alive": best[1]["alive"] if best else None,
                     "shown": shown_best[0] if shown_best else None,
                     "trader": dict(lv), "ours": (best[1]["p1"], best[1]["p0"]) if best else None})


# ─────────────────────────────── FVG ──────────────────────────────
def check_fvg(a, sym, cut, rows, tol=0.0015):
    boxes = [b for b in a["fvg"] if b.get("top") and b.get("bottom")]
    if not boxes:
        return
    ours = {}
    for tf, m in FVG_TF.items():
        if tf == "D":
            continue
        c = series(sym, m, cut)[-600:]
        if len(c) < 10:
            continue
        ours[tf] = find_fvgs(c)
    for b in boxes:
        hi, lo = max(b["top"], b["bottom"]), min(b["top"], b["bottom"])
        tf = b.get("tf")
        tf = "1D" if tf in ("D", "1d") else tf
        res = {"file": a["file"], "label": b.get("label"), "tf": tf, "lo": lo, "hi": hi, "src": b.get("src")}
        best = None
        for otf, items in ours.items():
            for g in items:
                ov = min(hi, g["hi"]) - max(lo, g["lo"])
                uni = max(hi, g["hi"]) - min(lo, g["lo"])
                iou = max(0.0, ov) / uni if uni > 0 else 0
                edge = max(abs(g["hi"] - hi), abs(g["lo"] - lo)) / hi
                ok = iou >= 0.5 or edge <= tol
                score = (otf == tf, ok, g["end"] is None, iou)
                if best is None or score > best[0]:
                    best = (score, otf, g, iou, edge)
        if best:
            (same, ok, active, iou), otf, g, iou, edge = best
            res.update(match=ok, same_tf=same, active=active, our_tf=otf, kind=g["kind"],
                       iou=round(iou, 2), edge=round(edge * 100, 3), our=(round(g["lo"], 2), round(g["hi"], 2)))
        rows.append(res)


# ──────────────────────────── структура ───────────────────────────
def check_structure(a, sym, cut, rows, ks=(2, 3, 4, 5, 6, 8)):
    labs = [s for s in a["structure"] if s.get("label") in ("HH", "HL", "LH", "LL") and s.get("price") and s.get("t")]
    if not labs:
        return
    m = TFMIN.get(str(a.get("chart_tf")))
    if not m:
        return
    c = series(sym, m, cut)
    if len(c) < 50:
        return
    zz = {k: zigzag(c[-1500:], k) for k in ks}
    T = c[-1500:, 0]
    for s in labs:
        t = ms(s["t"])
        res = {"file": a["file"], "tf": m, "label": s["label"], "price": s["price"]}
        for k in ks:
            hit = None
            for z in zz[k]:
                if abs(T[z["i"]] - t) <= 4 * m * 60_000 and abs(z["p"] - s["price"]) / s["price"] <= 0.0015:
                    hit = z
                    break
            res[f"k{k}"] = None if hit is None else (hit["label"] == s["label"])
        rows.append(res)


def main():
    A = json.load(open(os.path.join(HERE, "tests", "trader_markup.json")))
    fib, fvg, st = [], [], []
    for a in A:
        sym = a.get("symbol")
        if sym not in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
            continue
        cut = shot_time(a)
        if cut is None or cut < ms("2026-05-15 00:00"):
            continue
        check_fib(a, sym, cut, fib)
        check_fvg(a, sym, cut, fvg)
        check_structure(a, sym, cut, st)
    json.dump({"fib": fib, "fvg": fvg, "structure": st}, open("/tmp/vs_trader.json", "w"), default=str, indent=1)

    print("═" * 70, "\nFibDiv: сеток трейдера", len(fib))
    for r in sorted(fib, key=lambda r: (r["best"] is None, r["best"] or 0)):
        sh = "—" if r["shown"] is None else "%.3f%%" % (100 * r["shown"])
        print(f"  {r['file']:<24} {r['grid']:<6} n={r['n']:<2} лучшая {100*(r['best'] or 0):6.3f}% "
              f"{r['best_tf']} роль={r['best_role']} жива={r['best_alive']}  "
              f"среди показанных {sh}")
    multi = [r for r in fib if r["n"] >= 3 and r["best"] is not None]
    for th in (0.001, 0.002, 0.005):
        print(f"  сеток (≥3 уровней) с отклонением ≤{th*100:.1f}%: "
              f"{sum(r['best'] <= th for r in multi)}/{len(multi)}; "
              f"из них показаны дашбордом: {sum((r['shown'] or 9) <= th for r in multi)}")

    print("═" * 70, "\nFVG: рамок трейдера", len(fvg))
    c = Counter()
    for r in fvg:
        if not r.get("match"):
            c["нет совпадения"] += 1
        elif r["same_tf"] and r["active"]:
            c["совпала, тот же ТФ, у нас жива"] += 1
        elif r["same_tf"]:
            c["совпала, тот же ТФ, у нас уже погашена"] += 1
        else:
            c["совпала, другой ТФ"] += 1
    for k, v in c.most_common():
        print(f"  {k:<42} {v:>4}  ({100*v/len(fvg):.0f}%)")

    print("═" * 70, "\nСтруктура: меток трейдера", len(st))
    for k in (2, 3, 4, 5, 6, 8):
        found = [r[f"k{k}"] for r in st if r[f"k{k}"] is not None]
        print(f"  свинг k={k}: точка найдена {len(found)}/{len(st)}, метка совпала {sum(found)}")


if __name__ == "__main__":
    main()
