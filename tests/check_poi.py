#!/usr/bin/env python3
"""
Сверка зон интереса (dal_poi.py) с жёлтыми зонами трейдера
(tests/trader_yellow.json). Данные режутся на момент каждого снимка.

    python3 tests/check_poi.py            # перебор параметров
"""
import itertools
import json
import os
import sys

import numpy as np

HERE = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(__file__))
import check_vs_trader as C  # noqa: E402
from dal_poi import find_poi, find_poi_kde, find_poi_tight, find_poi_touch, nearest  # noqa: E402


def trader_zones():
    A = json.load(open(os.path.join(HERE, "tests", "trader_yellow.json")))
    out = []
    for a in A:
        if a.get("symbol") not in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
            continue
        zs = [z for z in a["zones"] if z.get("color") == "yellow" and z.get("top") and z.get("bottom")
              and "малый" not in (z.get("note") or "")]
        if not zs:
            continue
        cut = C.shot_time(a)
        if cut is None or cut < C.ms("2026-06-01 00:00"):
            continue
        out.append((a, cut, [(min(z["bottom"], z["top"]), max(z["bottom"], z["top"])) for z in zs]))
    return out


IOU = 0.4


def match(t, z, tol=0.002):
    lo, hi = t
    ov = min(hi, z["hi"]) - max(lo, z["lo"])
    uni = max(hi, z["hi"]) - min(lo, z["lo"])
    iou = max(0, ov) / uni if uni > 0 else 0
    edge = max(abs(z["hi"] - hi), abs(z["lo"] - lo)) / hi
    return iou >= IOU or edge <= tol, iou


def run(params, shots, verbose=False):
    tf, k, w, mt, lb, mode = params[:6]
    sep = params[6] if len(params) > 6 and mode in ('wick', 'bedge') else 0.0
    cutv = params[6] if len(params) > 6 else 0.5
    hit = tot = 0
    hit_near = 0
    prec_ok = prec_tot = 0
    rows = []
    for a, cut, tz in shots:
        c = C.series(a["symbol"], tf, cut)
        zs = (find_poi_touch(c[-lb:] if lb else c, w_atr=w, min_touch=mt, lam=cutv) if mode == 'touch'
              else find_poi_tight(c[-lb:] if lb else c, k=k, w_atr=w, min_touch=mt, lam=cutv) if mode == 'tight'
              else find_poi_kde(c[-lb:] if lb else c, k=k, bw_atr=w, cut=cutv, min_touch=mt) if mode == 'kde'
              else find_poi(c, k=k, w_atr=w, min_touch=mt, lookback=lb, mode=mode, min_sep=sep))
        price = float(c[-1, 4])
        near = nearest(zs, price, 3, 3)
        lo_v = min(t[0] for t in tz) * 0.998
        hi_v = max(t[1] for t in tz) * 1.002
        for t in tz:
            tot += 1
            ok = any(match(t, z)[0] for z in zs)
            okn = any(match(t, z)[0] for z in near)
            hit += ok
            hit_near += okn
            rows.append((a["file"], t, ok, okn))
        for z in zs:
            if z["hi"] < lo_v or z["lo"] > hi_v:
                continue
            prec_tot += 1
            prec_ok += any(match(t, z)[0] for t in tz)
    if verbose:
        return rows
    return hit / tot, hit_near / tot, (prec_ok / prec_tot if prec_tot else 0), prec_tot / len(shots)


def main():
    shots = trader_zones()
    print("скринов", len(shots), "зон", sum(len(s[2]) for s in shots))
    grid = list(itertools.product([240], [2], [0.6], [4], [None], ['wick'], [0, 0.5, 1, 2, 3])) + list(itertools.product([60], [3], [1.5], [4], [None], ['bedge'], [0, 1, 2, 3]))
    res = []
    for p in grid:
        try:
            r = run(p, shots)
        except Exception as e:                                # noqa: BLE001
            print(p, e)
            continue
        res.append((r, p))
    res.sort(key=lambda x: -(x[0][0] + x[0][2]))
    print("tf k w_atr min_touch | recall всех | recall ближайших 3+3 | точность в окне | зон в окне на скрин")
    for r, p in res[:15]:
        print(p, "| %.2f | %.2f | %.2f | %.1f" % r)


if __name__ == "__main__":
    main()
