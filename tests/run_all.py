#!/usr/bin/env python3
"""
Полный прогон проверок — запускать после КАЖДОЙ правки.

  1. Юнит-тесты правил (синтетика): FibDiv, структура/FVG, зоны интереса.
  2. Регрессия против разметки трейдера: метрики не должны упасть ниже
     зафиксированных в tests/baseline.json (допуск — tol).
  3. UI-тесты дашборда: поведение каждой настройки каждого индикатора.

    python3 tests/run_all.py            # всё
    python3 tests/run_all.py --no-ui    # без браузера
    python3 tests/run_all.py --update   # переписать baseline текущими значениями
    python3 tests/run_all.py --no-net   # без проверок на живом Bybit (WS, REST, сервер)
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
BASE = os.path.join(HERE, "baseline.json")


def run(cmd):
    r = subprocess.run([sys.executable] + cmd, cwd=ROOT, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def metrics():
    """Ключевые числа сверки с трейдером."""
    import numpy as np
    import check_vs_trader as C
    import check_poi as P
    from dal_fibdiv import grids_for_tf
    from dal_tools import resample_ohlc

    m = {}
    # FibDiv: эталонные сетки (отклонение лучшей из показанных, %)
    import check_fibdiv_real as F
    for name, sym, src, when, want in F.CASES:
        if name.startswith("13.10"):
            continue                     # сетка натянута до подтверждения — не эталон
        k = F.load(sym, src)
        k = k[k[:, 0] < F.ts(when)]
        best = 99.0
        for tf, mm in F.TFS:
            base = 60 if src == "1h" else 1
            if mm < base:
                continue
            c = resample_ohlc(k, mm) if mm != base else k
            for g in grids_for_tf(c[:-1], tf, lookback=F.LOOKBACK[tf]):
                err = max(abs(g["levels"][kk] - v) / v for kk, v in want.items()) * 100
                best = min(best, err)
        m[f"fib_ref_{name}"] = round(best, 3)

    # сверка со всеми скринами
    C.main.__globals__["print"] = lambda *a, **k: None
    C.main()
    R = json.load(open("/tmp/vs_trader.json"))
    multi = [r for r in R["fib"] if r["n"] >= 3 and r["best"] is not None]
    m["fib_grids_le_0.5pct"] = sum(r["best"] <= 0.005 for r in multi)
    m["fib_grids_shown_le_0.5pct"] = sum((r["shown"] or 9) <= 0.005 for r in multi)
    m["fib_grids_shown_le_0.1pct"] = sum((r["shown"] or 9) <= 0.001 for r in multi)
    fv = [r for r in R["fvg"] if r["label"] != "D"]
    m["fvg_match_pct"] = round(100 * sum(bool(r.get("match")) for r in fv) / len(fv), 1)
    st = R["structure"]
    m["struct_k2_found_pct"] = round(100 * sum(r["k2"] is not None for r in st) / len(st), 1)
    m["struct_k2_label_pct"] = round(100 * sum(bool(r["k2"]) for r in st) /
                                     max(1, sum(r["k2"] is not None for r in st)), 1)
    # блоки D: зелёные «D» трейдера найдены среди наших бычьих блоков (IoU ≥ 0.4)
    from dal_blocks import find_blocks
    A = json.load(open(os.path.join(HERE, "trader_markup.json")))
    hit = tot = 0
    for a in A:
        if a.get("symbol") not in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
            continue
        for b in a["fvg"]:
            if b.get("label") != "D" or not b.get("top") or not b.get("bottom"):
                continue
            cut = C.shot_time(a)
            hi, lo = max(b["top"], b["bottom"]), min(b["top"], b["bottom"])
            best = 0
            for mm in (5, 15, 60, 240):
                for z in find_blocks(C.series(a["symbol"], mm, cut)[-600:]):
                    if z["side"] == "up":
                        ov = min(hi, z["hi"]) - max(lo, z["lo"])
                        best = max(best, max(0, ov) / (max(hi, z["hi"]) - min(lo, z["lo"])))
            tot += 1
            hit += best >= 0.4
    m["blocks_D_recall_pct"] = round(100 * hit / max(1, tot), 1)

    shots = P.trader_zones()
    r4 = P.run((240, 2, 0.6, 4, None, "wick"), shots)
    m["poi_4h_recall_pct"] = round(100 * r4[0], 1)
    m["poi_4h_precision_pct"] = round(100 * r4[2], 1)
    import check_poi_htf as H
    m["poi_htf_lesson_hits"] = H.lesson_hits()
    m["poi_v2_lesson_hits"] = H.lesson_hits_v2()
    # структура «3 + 3» против разметки урока (BTC 1D, 9 вершин)
    import datetime as _dt
    import numpy as np
    from dal_structure import pivots_33
    D = np.load(os.path.join(HERE, "..", "dal_cache", "BTCUSDT_D.npz"))["k"]
    hs, ls, _ = pivots_33(D, lesson3=True)
    v = [(i, "H") for i in hs] + [(i, "L") for i in ls]
    gt = json.load(open(os.path.join(HERE, "trader_structure_1d.json")))["vertices"]
    day = lambda i: _dt.datetime.utcfromtimestamp(D[i, 0] / 1000).date()                # noqa: E731
    m["struct33_lesson_hits"] = sum(any(tt == t and abs((day(i) - _dt.date.fromisoformat(d)).days) <= 2
                                        for i, tt in v) for t, d in gt)
    return m


# в какую сторону «хуже»: для отклонений — рост, для долей — падение
LOWER_IS_BETTER = ("fib_ref_",)


def main():
    args = set(sys.argv[1:])
    fails = 0

    print("── 1. Юнит-тесты")
    r = subprocess.run(["node", os.path.join("tests", "mtf_ema_test.js")], cwd=ROOT, capture_output=True, text=True)
    print(f"  {'ok  ' if r.returncode == 0 else 'FAIL'} mtf_ema_test.js")
    fails += r.returncode != 0
    for t in ("test_fibdiv.py", "test_structure.py", "test_poi.py", "test_blocks_liq.py", "test_live.py"):
        code, out = run([os.path.join("tests", t)])
        bad = [l for l in out.splitlines() if l.startswith("FAIL")]
        print(f"  {'ok  ' if code == 0 else 'FAIL'} {t}  ({out.count(chr(10) + 'ok') + out.startswith('ok')} ok)")
        for l in bad:
            print("      ", l)
        fails += code != 0
    code, out = run([os.path.join("tests", "test_dal_levels_html.py")])
    print(f"  {'ok  ' if code == 0 else 'FAIL'} test_dal_levels_html.py")
    if code: print(out)
    fails += code != 0
    code, out = run([os.path.join("tests", "test_server_scheduler.py")])
    print(f"  {'ok  ' if code == 0 else 'FAIL'} test_server_scheduler.py")
    if code: print(out)
    fails += code != 0

    print("── 2. Регрессия против разметки трейдера")
    m = metrics()
    if "--update" in args or not os.path.exists(BASE):
        json.dump({"metrics": m, "tol": {"fib_ref_": 0.05, "pct": 2.0, "count": 1}},
                  open(BASE, "w"), indent=1, ensure_ascii=False)
        print("  baseline записан:", BASE)
    base = json.load(open(BASE))
    tol = base["tol"]
    for k, v in m.items():
        b = base["metrics"].get(k)
        if b is None:
            print(f"  new  {k} = {v}")
            continue
        if k.startswith(LOWER_IS_BETTER):
            ok = v <= b + tol["fib_ref_"]
        elif k.endswith("_pct"):
            ok = v >= b - tol["pct"]
        else:
            ok = v >= b - tol["count"]
        fails += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {k:<34} {v:>8}   (база {b})")

    if "--no-ui" not in args:
        print("── 3. UI-тесты дашборда")
        code, out = run([os.path.join("tests", "snapshot_at.py"), "2026-11-24 10:30", "/tmp/snap_ui.json",
                         "BTCUSDT", "ETHUSDT"])
        if code:
            print(out)
            fails += 1
        else:
            code, out = run([os.path.join("tests", "ui_test.py"), "/tmp/snap_ui.json"])
            for l in out.splitlines():
                if l.startswith(("FAIL", "UI:")):
                    print("  ", l)
            fails += code != 0

    if "--no-net" not in args:
        print("── 4. Живые данные на настоящем Bybit (WS, запасной домен, REST, сервер)")
        for t in ("test_live_net.py", "test_server_live.py"):
            code, out = run([os.path.join("tests", t)])
            if code == 2:
                print(f"  skip {t}: нет сети до Bybit")
                continue
            for l in out.splitlines():
                if l.startswith(("──", "   FAIL", "   OHLC", "   событий", "ИТОГ")):
                    print("  ", l.strip())
            fails += code != 0

    print("\nИТОГ:", "всё зелёное" if not fails else f"провалов: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
