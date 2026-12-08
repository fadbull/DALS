#!/usr/bin/env python3
"""Сверка старших зон (1W/1D, find_poi_htf) с жёлтыми зонами трейдера.
    python3 tests/check_poi_htf.py"""
import itertools, os, sys
import numpy as np
HERE = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(__file__))
import check_poi as P
from dal_poi import find_poi_htf, nearest

_c = {}
def load(sym, tf):
    key = (sym, tf)
    if key not in _c:
        _c[key] = np.load(os.path.join(HERE, "dal_cache", f"{sym}_{tf}.npz"))["k"]
    return _c[key]

def cut_series(sym, tf, cut):
    k = load(sym, tf)
    step = 86_400_000 if tf == "D" else 7 * 86_400_000
    k = k[k[:, 0] + step <= cut]          # только закрытые
    return k

def shots(min_w=0.0, tfs=None):
    out = []
    for a, cut, tz in P.trader_zones():
        if a["symbol"] not in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
            continue
        if tfs and str(a.get("chart_tf")) not in tfs:
            continue
        tz = [t for t in tz if (t[1] - t[0]) / t[1] * 100 >= min_w]
        if tz:
            out.append((a, cut, tz))
    return out

def evaluate(tf, kw, S):
    hit = hitn = tot = pt = po = 0
    for a, cut, tz in S:
        c = cut_series(a["symbol"], tf, cut)
        zs = find_poi_htf(c, **kw)
        price = float(c[-1, 4])
        near = nearest(zs, price, 3, 3)
        lo_v = min(t[0] for t in tz) * .995; hi_v = max(t[1] for t in tz) * 1.005
        for t in tz:
            tot += 1
            hit += any(P.match(t, z)[0] for z in zs)
            hitn += any(P.match(t, z)[0] for z in near)
        for z in zs:
            if z["hi"] < lo_v or z["lo"] > hi_v: continue
            pt += 1; po += any(P.match(t, z)[0] for t in tz)
    return hit / tot, hitn / tot, (po / pt if pt else 0), pt / len(S), tot

# Эталон: картинка урока (06.08.2026, цена 64 975), три прямоугольника трейдера на 1D.
LESSON_CUT = "2026-08-06 12:00"
LESSON_ZONES = [(80192.0, 84500.0), (64570.0, 66650.0), (52340.0, 55770.0)]


def lesson_hits(iou_min=0.5):
    """Сколько из трёх зон трейдера воспроизводит build_poi(1W+1D) на дату урока."""
    import datetime as dt
    from dal_poi import find_poi_htf, HTF_SETS
    cut = dt.datetime.strptime(LESSON_CUT, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc).timestamp() * 1000
    d, w = cut_series("BTCUSDT", "D", cut), cut_series("BTCUSDT", "W", cut)
    out = [dict(z, tf="1D") for z in find_poi_htf(d, **HTF_SETS["1D"])]   # весь список, без отбора ближайших
    hit = 0
    for lo, hi in LESSON_ZONES:
        best = 0
        for z in out:
            if z["tf"] != "1D":
                continue
            ov = min(hi, z["hi"]) - max(lo, z["lo"])
            best = max(best, max(0, ov) / (max(hi, z["hi"]) - min(lo, z["lo"])))
        hit += best >= iou_min
    return hit


def lesson_hits_v2(iou_min=0.5):
    """Сколько из 6 эталонных дневных зон трейдера находит find_poi_v2 (IoU ≥ iou_min)."""
    import datetime as dt
    import json
    from dal_poi import find_poi_v2, V2_SETS
    G = json.load(open(os.path.join(HERE, "tests", "trader_poi_htf.json")))["sets"]
    hit = 0
    for g in G:
        cut = dt.datetime.strptime(g["cut"], "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000
        zs = find_poi_v2(cut_series("BTCUSDT", "D", cut), **V2_SETS["1D"])
        for lo, hi in g["zones"]:
            best = max([max(0, min(hi, z["hi"]) - max(lo, z["lo"])) / (max(hi, z["hi"]) - min(lo, z["lo"])) for z in zs] or [0])
            hit += best >= iou_min
    return hit


if __name__ == "__main__":
    print("зоны v2: эталонов найдено", lesson_hits_v2(), "из 6")
    print("зоны урока воспроизведено:", lesson_hits(), "из", len(LESSON_ZONES))
    S = shots()
    print("скринов", len(S), "зон", sum(len(s[2]) for s in S))
    for lab, min_w in (("все", 0), ("шире 0.8%", 0.8), ("шире 1.5%", 1.5)):
        SS = shots(min_w)
        print("==", lab, len(SS), "скринов", sum(len(s[2]) for s in SS), "зон")
        for tf in ("D", "W"):
            res = []
            for k, w, mt, mv, bd in itertools.product([2], [1.0, 1.5, 2.5], [2, 3], [1.0, 2.0], ["tips", "bodies", "rej"]):
                kw = dict(k=k, w_atr=w, min_touch=mt, move_atr=mv, bounds=bd)
                try: r = evaluate(tf, kw, SS)
                except Exception as e: continue
                res.append((r[0] + r[2], r, kw))
            res.sort(key=lambda x: -x[0])
            for _, r, kw in res[:4]:
                print(tf, kw, "| recall %.2f | рядом %.2f | точн %.2f | зон/скрин %.1f" % r[:4])
