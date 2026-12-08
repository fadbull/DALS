#!/usr/bin/env python3
"""Синтетические проверки правил FibDiv. Запуск: python3 tests/test_fibdiv.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dal_fibdiv import find_impulses, evaluate  # noqa: E402


def bars(rows):
    """rows: (o,h,l,c) → массив (ts,o,h,l,c,v), шаг 1 час."""
    return np.array([[i * 3_600_000, *r, 1.0] for i, r in enumerate(rows)], float)


def run(rows, **kw):
    kw.setdefault("size_atr", 0.0)
    return find_impulses(bars(rows), k=2, **kw)


def up_impulse():
    # 0..2: подход к лою, 3: лой 90 (точка 1), 4..7 зелёные до 120
    return [(102, 103, 99, 100), (100, 101, 96, 97), (97, 98, 93, 94),
            (94, 96, 90, 95), (95, 104, 94, 103), (103, 112, 102, 111),
            (111, 118, 110, 117), (117, 120, 116, 119)]


def test_three_red():
    rows = up_impulse() + [
        (119, 123, 115, 116),   # 1-я красная, тень выше 120 — в 0 не идёт
        (116, 117, 112, 113),   # 2-я красная, тело ниже 1-й
        (113, 115, 111, 114),   # зелёная внутри — допустима
        (114, 114.5, 110, 111),  # 3-я красная
    ]
    imps = [i for i in run(rows) if i["dir"] == "up"]
    assert imps, "импульс не найден"
    i = imps[-1]
    assert i["p1"] == 90 and i["p0"] == 120, (i["p1"], i["p0"])
    assert i["rule"] == "3 свечи" and i["conf"] == 11, i


def test_second_red_must_be_deeper():
    rows = up_impulse() + [
        (119, 119.5, 114, 115),  # 1-я красная, close 115
        (115.5, 117, 115.2, 116),  # зелёная
        (116, 116.5, 115.5, 115.8),  # красная, но close 115.8 > 115 — не 2-я
        (115.8, 116, 113, 113.5),  # вот это 2-я
    ]
    assert not [i for i in run(rows) if i["dir"] == "up"], "рано подтвердили"
    rows.append((113.5, 114, 112, 112.5))   # 3-я
    imps = [i for i in run(rows) if i["dir"] == "up"]
    assert imps and imps[-1]["conf"] == len(rows) - 1


def test_body_close_above_moves_zero():
    rows = up_impulse() + [
        (119, 119.5, 116, 117),   # 1-я красная (high 119.5)
        (117, 125, 116.5, 124),   # закрылась выше её экстремума → 0 переносится
        (124, 124.2, 120, 121),   # красные заново
        (121, 121.5, 118, 119),
        (119, 119.4, 117, 118),
    ]
    i = [i for i in run(rows) if i["dir"] == "up"][-1]
    assert i["p0"] == 125, i["p0"]


def test_quick_618_exception():
    rows = up_impulse() + [(119, 119.5, 100, 101)]  # одна свеча ниже 0.618 (101.46)
    i = [i for i in run(rows) if i["dir"] == "up"][-1]
    assert i["rule"] == "0.618" and i["p0"] == 120


def test_break_of_one_cancels():
    rows = up_impulse() + [(119, 119.5, 100, 101), (101, 102, 89, 95), (95, 96, 88, 89)]
    # 0.618 пройден → подтверждение; прокол 1 тенью (89, close 95) — жива; закрытие 89 < 90 → отмена
    imps = [i for i in run(rows) if i["dir"] == "up" and i["p1"] == 90]
    ev = evaluate(bars(rows[:-1]), imps[-1])
    assert ev["alive"] and ev["pierced_1"], ev
    ev = evaluate(bars(rows), imps[-1])
    assert not ev["alive"] and "отменена" in ev["status"], ev["status"]


def test_lifecycle_targets():
    rows = up_impulse() + [
        (119, 119.5, 114, 115), (115, 116, 110, 111), (111, 112, 106, 107),  # 3 красные
        (107, 108, 103, 104),     # тело на 0.533 (104) — откат в 0.5–0.618
        (104, 112, 103.5, 111), (111, 121, 110, 120.5), (120.5, 126, 120, 125.5),  # −0.18 = 125.4
    ]
    i = [i for i in run(rows) if i["dir"] == "up"][-1]
    ev = evaluate(bars(rows), i)
    assert 0.5 <= ev["depth_body"] <= 0.618, ev["depth_body"]
    assert ev["target"] == ["-0.18", "-0.618"], ev["target"]
    assert "фиксации" in ev["status"], ev["status"]
    rows.append((125.5, 138.4, 125, 138))  # −0.618 = 138.54 не достигнут
    assert evaluate(bars(rows), i)["alive"]
    rows.append((138, 139, 137, 138.6))   # касание −0.618
    assert not evaluate(bars(rows), i)["alive"]


def test_down_mirror():
    rows = [(200 - o, 200 - l, 200 - h, 200 - c) for o, h, l, c in up_impulse()] + [
        (81, 85, 77, 84), (84, 88, 83, 87), (87, 89, 85, 86), (86, 90, 85.5, 89)]
    i = [i for i in run(rows) if i["dir"] == "down"][-1]
    assert i["p1"] == 110 and i["p0"] == 80, (i["p1"], i["p0"])


def test_spike_zero_stays_when_bodies_do_not_go_further():
    rows = up_impulse()[:-1] + [
        (111, 140, 110, 119), (117, 118.5, 116, 118),
        (118, 118.4, 114, 115), (115, 116, 111, 112), (112, 113, 108, 109)]
    i = [i for i in run(rows) if i["dir"] == "up"][-1]
    assert i["p0"] == 140, i["p0"]


def test_shallow_pullback_status_clears_in_entry_zone():
    rows = up_impulse() + [
        (119, 119.5, 115, 116), (116, 117, 112, 113), (113, 115, 111, 114), (114, 114.5, 110, 111),
        (111, 122, 110.5, 121), (121, 129, 120.5, 128.5),
        (128.5, 129, 112, 113), (113, 113.5, 103, 104)]
    c = bars(rows)
    i = [x for x in find_impulses(c, k=2, size_atr=0.0) if x["dir"] == "up" and x["p1"] == 90][-1]
    assert evaluate(c, i)["status"] == "в зоне набора"


def test_grid_roles_invariants():
    from dal_fibdiv import grids_for_tf
    rng = np.random.default_rng(7)
    seen = set()
    for _ in range(40):
        p = 100 + np.cumsum(rng.normal(0, 1.2, 320))
        o = np.r_[p[0], p[:-1]]
        c = np.column_stack([np.arange(320) * 3_600_000, o, np.maximum(o, p) + 0.4, np.minimum(o, p) - 0.4, p, np.ones(320)])
        gs = grids_for_tf(c, "1h", size_atr=1.0)
        if not gs:
            continue
        roles = [g["role"] for g in gs]
        seen.update(roles)
        assert roles[0] == "main" and roles.count("main") == 1, roles
        assert set(roles) <= {"main", "against", "with", "fresh"} and len(gs) <= 4, roles
        assert len(set(roles)) == len(roles), roles
        assert sum(g["latest"] for g in gs) <= 1 and gs[0]["depth"] == 0
        main_dir = gs[0]["dir"]
        for g in gs[1:]:
            if g["role"] != "fresh":
                assert (g["dir"] != main_dir) == (g["role"] == "against"), g["role"]
                assert g["depth"] >= 1
    assert {"against", "with"} & seen, seen


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as e:
                fails += 1
                print("FAIL", name, e)
    sys.exit(1 if fails else 0)
