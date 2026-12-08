#!/usr/bin/env python3
"""Синтетические проверки структуры, FVG/IFVG/BPR. Запуск: python3 tests/test_structure.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dal_structure import zigzag, analyze, shift_level, trendlines, build_structure  # noqa: E402
from dal_fvg import find_fvgs  # noqa: E402


def path(turns, per=6):
    """Ломаная через точки turns → свечи (каждая нога per свечей)."""
    closes = [turns[0]]
    for a, b in zip(turns, turns[1:]):
        closes += list(np.linspace(a, b, per + 1)[1:])
    rows = []
    for i in range(1, len(closes)):
        o, cl = closes[i - 1], closes[i]
        rows.append([i * 60_000, o, max(o, cl) + .1, min(o, cl) - .1, cl, 1.0])
    return np.array(rows, float)


def bars(rows):
    return np.array([[i * 60_000, *r, 1.0] for i, r in enumerate(rows)], float)


def test_labels():
    c = path([100, 110, 105, 115, 108, 112, 100], per=6)
    zz = zigzag(c, 2)
    labels = [z["label"] for z in zz]
    # 110 HH, 105 LL(первый лой), 115 HH, 108 HL, 112 LH
    assert labels[:5] == ["HH", "LL", "HH", "HL", "LH"], labels


def test_confirm_then_bos():
    # рост: 100→110→104→116 (Confirm пробит) →108→120 (Confirm) →95 (BOS вниз)
    c = path([100, 110, 104, 116, 108, 120, 95], per=6)
    an = analyze(c, 2)
    types = [(e["type"], e["dir"]) for e in an["events"]]
    assert ("Confirm", "up") in types, types
    assert types[-1] == ("BOS", "down"), types
    assert an["trend"] == -1
    # BOS роста перед сломом — лой 108, из которого поставлен хай 120
    brk = an["events"][-1]
    assert abs(brk["from"]["p"] - 107.9) < 0.2, brk


def test_sms_weak_low():
    # рост, хай 116 не обновлён (LH 113) → SMS, слабый лой 109 ломается
    c = path([100, 110, 104, 116, 109, 113, 103], per=6)
    an = analyze(c, 2)
    assert an["sms"], "SMS не найден"
    assert abs(an["sms"][0]["weak"]["p"] - 108.9) < 0.2, an["sms"]
    assert any(e["type"] == "BOS" and e.get("sms") for e in an["events"]), an["events"]
    # после слома слабого лоя прежний BOS (104) стал Confirm падения и был пробит
    assert an["events"][-1]["type"] == "Confirm" and abs(an["events"][-1]["from"]["p"] - 103.9) < .2


def test_shift():
    rows = [(100, 101, 99, 100.5), (100.5, 102, 100, 101.8), (101.8, 103, 101.5, 102.9),
            (102.9, 103.5, 101.2, 103.2),   # сняла лой предыдущей (101.5) — кандидат Shift
            (103.2, 105, 103, 104.8), (104.8, 105.2, 103.8, 104), (104, 104.2, 102.5, 102.6),
            (102.6, 102.8, 100.9, 101)]     # закрытие ниже 101.2 — пробой Shift
    c = bars(rows)
    zz = [{"i": 0, "type": "L", "p": 99.0, "label": "LL"}]
    sh = shift_level(c, zz)
    assert sh and sh["dir"] == "down" and abs(sh["p"] - 101.2) < 1e-9, sh
    assert sh["break"] == 7, sh


def test_fvg_wick_does_not_kill():
    rows = [(100, 101, 99.5, 100.8), (100.8, 104, 100.7, 103.8), (103.8, 105, 102, 104.5),  # FVG 101..102
            (104.5, 104.6, 100.5, 103),   # тень ниже 101, закрытие выше — жив, реакция
            (103, 104, 102.5, 103.5)]
    g = [x for x in find_fvgs(bars(rows)) if x["kind"] == "FVG"][0]
    assert g["end"] is None and g["reacted"], g


def test_single_close_is_not_hold():
    base = [(100, 101, 99.5, 100.8), (100.8, 104, 100.7, 103.8), (103.8, 105, 102, 104.5)]
    # одно закрытие ниже 101 и сразу возврат — закрепа нет, FVG жив
    c = bars(base + [(104.5, 104.6, 100.5, 100.9), (100.9, 103, 100.8, 102.5)])
    g = [x for x in find_fvgs(c) if x["kind"] == "FVG"][0]
    assert g["end"] is None, g


def test_ifvg_vs_worked_out():
    base = [(100, 101, 99.5, 100.8), (100.8, 104, 100.7, 103.8), (103.8, 105, 102, 104.5)]
    # сразу закрытие ниже 101 без реакции → IFVG
    c1 = bars(base + [(104.5, 104.6, 99, 99.5), (99.5, 100, 98.5, 99)])   # закрытие + удержание
    kinds = [x["kind"] for x in find_fvgs(c1)]
    assert "IFVG" in kinds, kinds
    # сначала реакция (зашла и закрылась выше 102), потом пробой → не инверсия
    c2 = bars(base + [(104.5, 104.6, 101.5, 103), (103, 103.2, 99, 99.5), (99.5, 100, 98.5, 99)])
    kinds = [x["kind"] for x in find_fvgs(c2)]
    assert "IFVG" not in kinds, kinds


def test_bpr():
    rows = [(100, 101, 99.5, 100.8), (100.8, 104, 100.7, 103.8), (103.8, 105, 102, 104.5),  # бычий 101..102
            (104.5, 104.6, 101.6, 101.8),
            (101.8, 101.9, 98, 98.2),      # медвежий FVG 101.5..101.6? нет — см. ниже
            (98.2, 99, 97, 97.5)]
    # медвежий FVG: лой свечи 3 (101.6) > хай свечи 5 (99) → 99..101.6; пересечение с 101..102 = 101..101.6
    rows.append((97.5, 98, 96.5, 97))     # удержание под бычьим FVG — закреп
    out = find_fvgs(bars(rows))
    bpr = [x for x in out if x["kind"] == "BPR"]
    assert any(abs(b["lo"] - 101) < 1e-9 and abs(b["hi"] - 101.6) < 1e-9 for b in bpr), out


def test_support_trendline_break():
    # падение, затем коррекция вверх «ёлочкой» и пробой её опорной
    c = path([130, 100, 108, 104, 112, 108, 116, 112, 120, 90], per=5)
    zz = zigzag(c, 5)
    an = analyze(c, 5)
    tl = trendlines(c[:-6], zigzag(c[:-6], 5), -1)
    sup = [t for t in tl if t["kind"] == "support"]
    assert sup, tl
    tl2 = trendlines(c, zz, -1)
    sup2 = [t for t in tl2 if t["kind"] == "support"]
    assert sup2 and sup2[0]["break"] is not None, sup2


def test_build_structure_smoke():
    c = path([100, 110, 104, 116, 108, 120, 95, 102, 90], per=8)
    s = build_structure(c, k=2)
    assert s["points"] and s["events"] and s["trend"] == -1, s.keys()


def test_channel_lines_rising_support_and_break():
    """Растущие лои, каждый из которых дал новый хай → линия поддержки; пробой — закрытие под линией."""
    from dal_structure import channel_lines
    pts = [100, 110, 103, 114, 106, 118, 109, 122, 113, 126]     # лой↑ 103,106,109,113 / хай↑
    rows = []
    t = 0
    for a, b in zip(pts, pts[1:]):
        for x in np.linspace(a, b, 6)[:-1]:
            rows.append([t * 3_600_000, x, x + 0.4, x - 0.4, x, 1]); t += 1
    for x in np.linspace(126, 100, 12):                           # обвал: пробой поддержки
        rows.append([t * 3_600_000, x, x + 0.4, x - 0.4, x, 1]); t += 1
    c = np.array(rows, float)
    lines = channel_lines(c, k=2)
    lo = [l for l in lines if l["kind"] == "lower"]
    assert lo, lines
    assert lo[0]["touches"] >= 2 and lo[0]["p1"] > lo[0]["p0"] and lo[0]["break"] is not None, lo[0]


def test_weak_hidden_after_wick_sweep():
    from dal_structure import _weak_alive
    c = np.array([[i, 10, 11, 9, 10, 1] for i in range(10)], float)
    w = {"i": 3, "p": 11.5}
    assert _weak_alive(c, w, -1) is w, "не снят — показываем"
    c[7, 2] = 11.6                                   # тень зашла за слабый хай
    assert _weak_alive(c, w, -1) is None, "снят тенью — скрываем"
    assert _weak_alive(c, {"i": 3, "p": 8.5}, 1) is not None


def test_rule33_needs_three_progressive_candles():
    """Хай засчитывается только после 3 красных, каждая открылась и закрылась ниже предыдущей."""
    from dal_structure import pivots_33
    def bar(o, c):
        return [0, o, max(o, c) + .2, min(o, c) - .2, c, 1]
    up = [bar(10 + i, 11 + i) for i in range(4)]                 # 4 зелёные вверх → хай у 14.2
    two = [bar(14, 13), bar(13, 12), bar(12, 12.5)]              # 2 красные + зелёная — мало
    c = np.array(up + two, float)
    hs, ls, _ = pivots_33(c)
    assert not hs, hs
    c = np.array(up + [bar(14, 13), bar(13, 12), bar(12, 11)], float)   # 3 красные подряд
    hs, ls, known = pivots_33(c)
    assert hs == [3] and known[3] == 6, (hs, known)


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print("ok  ", name)
            except Exception as e:                       # noqa: BLE001
                fails += 1
                print("FAIL", name, type(e).__name__, e)
    sys.exit(1 if fails else 0)
