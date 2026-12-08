```python
#!/usr/bin/env python3
"""
tools_patch_tf.py — добавляет таймфреймы 1m, 3m, 1W на дашборд.
Запускать из корня проекта.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent

def patch_file(path: Path, old: str, new: str, desc: str):
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, f"{path}: expected 1 occurrence of {old[:60]!r}, found {text.count(old)}"
    text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print(f"  ✓ {desc}")

def main():
    edits = 0

    # 1. dal_levels.py
    p = ROOT / "dal_levels.py"
    old_chart = 'CHART_TFS = [("5m", 5), ("15m", 15), ("1h", 60), ("4h", 240), ("1D", 1440)]'
    new_chart = 'CHART_TFS = [("1m", 1), ("3m", 3), ("5m", 5), ("15m", 15), ("1h", 60), ("4h", 240), ("1D", 1440), ("1W", 10080)]'
    patch_file(p, old_chart, new_chart, "dal_levels.py CHART_TFS")
    edits += 1

    old_tf_bars = 'TF_BARS = {5: 900, 15: 900, 60: 800, 240: 400, 1440: 400}'
    new_tf_bars = 'TF_BARS = {1: 900, 3: 900, 5: 900, 15: 900, 60: 800, 240: 400, 1440: 400, 10080: 300}'
    patch_file(p, old_tf_bars, new_tf_bars, "dal_levels.py TF_BARS")
    edits += 1

    # 2. dal_live.py — last_tf_bar
    p = ROOT / "dal_live.py"
    old_last_tf = '''def last_tf_bar(k: np.ndarray, minutes: int) -> dict | None:
    """Последняя свеча ТФ из минуток (только хвост — дёшево)."""
    if not len(k):
        return None
    step = minutes * 60_000
    b = int(k[-1, 0]) // step * step
    i = int(np.searchsorted(k[:, 0], b, "left"))
    r = k[i:]
    return {"time": b // 1000, "open": float(r[0, 1]), "high": float(r[:, 2].max()),
            "low": float(r[:, 3].min()), "close": float(r[-1, 4]), "volume": float(r[:, 5].sum())}'''
    new_last_tf = '''def last_tf_bar(k: np.ndarray, minutes: int) -> dict | None:
    """Последняя свеча ТФ из минуток (только хвост — дёшево)."""
    if not len(k):
        return None
    step = minutes * 60_000
    if minutes == 10080:  # 1W — неделя начинается в понедельник 00:00 UTC
        off = 4 * 86_400_000  # 1970-01-01 — четверг, сдвиг до понедельника
        b = (int(k[-1, 0]) - off) // step * step + off
    else:
        b = int(k[-1, 0]) // step * step
    i = int(np.searchsorted(k[:, 0], b, "left"))
    r = k[i:]
    return {"time": b // 1000, "open": float(r[0, 1]), "high": float(r[:, 2].max()),
            "low": float(r[:, 3].min()), "close": float(r[-1, 4]), "volume": float(r[:, 5].sum())}'''
    patch_file(p, old_last_tf, new_last_tf, "dal_live.py last_tf_bar")
    edits += 1

    # 3. dal_server.py
    p = ROOT / "dal_server.py"
    old_daily_min = 'DAILY_MIN = 1440\n\n\ndef rebuild_candles(sym: str) -> dict:'
    new_daily_min = 'DAILY_MIN = 1440\nWEEKLY_MIN = 10080\n\n\ndef rebuild_candles(sym: str) -> dict:'
    patch_file(p, old_daily_min, new_daily_min, "dal_server.py WEEKLY_MIN constant")
    edits += 1

    old_rebuild = '''def rebuild_candles(sym: str) -> dict:
    k = BARS[sym]
    out = {str(m): resample(k, m, TF_BARS[m]) for _, m in CHART_TFS if m != DAILY_MIN}
    out[str(DAILY_MIN)] = STATE["symbols"].get(sym, {}).get("candles", {}).get(str(DAILY_MIN)) or []
    return out'''
    new_rebuild = '''def rebuild_candles(sym: str) -> dict:
    k = BARS[sym]
    out = {str(m): resample(k, m, TF_BARS[m]) for _, m in CHART_TFS if m not in (DAILY_MIN, WEEKLY_MIN)}
    out[str(DAILY_MIN)] = STATE["symbols"].get(sym, {}).get("candles", {}).get(str(DAILY_MIN)) or []
    out[str(WEEKLY_MIN)] = STATE["symbols"].get(sym, {}).get("candles", {}).get(str(WEEKLY_MIN)) or []
    return out'''
    patch_file(p, old_rebuild, new_rebuild, "dal_server.py rebuild_candles")
    edits += 1

    old_markup = '''        daily = fetch_daily(sym, TF_BARS[1440])
        tools = {}
        if build_tools is not None:
            try:
                tools = build_tools(k, now, daily, fetch_klines(sym, "240", 1000),
                                    fetch_klines(sym, "D", 1000), fetch_klines(sym, "W", 400))
            except Exception as exc:                        # noqa: BLE001
                log(f"[{sym}] разметка не построена: {exc}")
        meta = META[sym]
        with LOCK:
            prev = STATE["symbols"].get(sym, {})
            candles = prev.get("candles") or rebuild_candles(sym)
            if daily:
                candles["1440"] = daily
            STATE["symbols"][sym] = {'''
    new_markup = '''        daily = fetch_daily(sym, TF_BARS[1440])
        weekly_raw = fetch_klines(sym, "W", 400)
        tools = {}
        if build_tools is not None:
            try:
                tools = build_tools(k, now, daily, fetch_klines(sym, "240", 1000),
                                    fetch_klines(sym, "D", 1000), weekly_raw)
            except Exception as exc:                        # noqa: BLE001
                log(f"[{sym}] разметка не построена: {exc}")
        meta = META[sym]
        with LOCK:
            prev = STATE["symbols"].get(sym, {})
            candles = prev.get("candles") or rebuild_candles(sym)
            if daily:
                candles["1440"] = daily
            if weekly_raw:
                candles["10080"] = [{"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]), "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])} for r in weekly_raw[-TF_BARS[WEEKLY_MIN]:]]
            STATE["symbols"][sym] = {'''
    patch_file(p, old_markup, new_markup, "dal_server.py markup update")
    edits += 1

    # 4. dal_tools.py — build_tools
    p = ROOT / "dal_tools.py"
    old_build_tools_sig = '''def build_tools(k: np.ndarray, now_ms: int, daily: list[dict] | None = None,
                h4: np.ndarray | None = None, d_long: np.ndarray | None = None,
                w_long: np.ndarray | None = None) -> dict:
    """
    c5 = resample_ohlc(k, 5)'''
    new_build_tools_sig = '''def build_tools(k: np.ndarray, now_ms: int, daily: list[dict] | None = None,
                h4: np.ndarray | None = None, d_long: np.ndarray | None = None,
                w_long: np.ndarray | None = None) -> dict:
    """
    c5 = resample_ohlc(k, 5)
    c3 = resample_ohlc(k, 3)
    cw = w_long if w_long is not None and len(w_long) >= 30 else None'''
    patch_file(p, old_build_tools_sig, new_build_tools_sig, "dal_tools.py build_tools c3/cw")
    edits += 1

    old_struct_loop = '''    structure, structure5 = {}, {}
    for key, cc in (("5", c5), ("15", c15), ("60", c1h), ("240", c4h), ("1440", c1d)):
        for dst, kk, ki in ((structure, 2, 1), (structure5, 5, 2)):
            try:
                dst[key] = build_structure(cc[-1500:], k=kk, k_int=ki)
            except Exception as exc:                       # noqa: BLE001
                dst[key] = {"error": str(exc)}'''
    new_struct_loop = '''    structure, structure5 = {}, {}
    for key, cc in (("1", k), ("3", c3), ("5", c5), ("15", c15), ("60", c1h), ("240", c4h), ("1440", c1d), ("10080", cw)):
        if cc is None:
            continue
        for dst, kk, ki in ((structure, 2, 1), (structure5, 5, 2)):
            try:
                dst[key] = build_structure(cc[-1500:], k=kk, k_int=ki)
            except Exception as exc:                       # noqa: BLE001
                dst[key] = {"error": str(exc)}'''
    patch_file(p, old_struct_loop, new_struct_loop, "dal_tools.py structure loop")
    edits += 1

    old_liq_loop = '''    liquidity = {}
    for key, cc in (("5", c5), ("15", c15), ("60", c1h), ("240", c4h), ("1440", c1d)):
        try:
            liquidity[key] = build_liquidity(cc)
        except Exception as exc:                           # noqa: BLE001
            liquidity[key] = {"error": str(exc)}'''
    new_liq_loop = '''    liquidity = {}
    for key, cc in (("1", k), ("3", c3), ("5", c5), ("15", c15), ("60", c1h), ("240", c4h), ("1440", c1d), ("10080", cw)):
        if cc is None:
            continue
        try:
            liquidity[key] = build_liquidity(cc)
        except Exception as exc:                           # noqa: BLE001
            liquidity[key] = {"error": str(exc)}'''
    patch_file(p, old_liq_loop, new_liq_loop, "dal_tools.py liquidity loop")
    edits += 1

    # 5. tests/snapshot_at.py
    p = ROOT / "tests" / "snapshot_at.py"
    old_candles = '''        candles = {str(mm): resample(k, mm, TF_BARS[mm]) for _, mm in CHART_TFS if mm != 1440}
        candles["1440"] = daily
        tick = 0.1 if sym.startswith("BTC") else 0.01'''
    new_candles = '''        candles = {str(mm): resample(k, mm, TF_BARS[mm]) for _, mm in CHART_TFS if mm not in (1440, 10080)}
        candles["1440"] = daily
        w_raw = cache_tf(sym, "W")
        candles["10080"] = [{"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]), "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])} for r in w_raw if int(r[0]) < now] if w_raw else []
        tick = 0.1 if sym.startswith("BTC") else 0.01'''
    patch_file(p, old_candles, new_candles, "tests/snapshot_at.py candles")
    edits += 1

    # 6. dashboard/app.js
    p = ROOT / "dashboard" / "app.js"
    old_tflist = 'const TFLIST = [["5м","5"],["15м","15"],["1ч","60"],["4ч","240"],["Д","1440"]];'
    new_tflist = 'const TFLIST = [["1м","1"],["3м","3"],["5м","5"],["15м","15"],["1ч","60"],["4ч","240"],["Д","1440"],["Н","10080"]];'
    patch_file(p, old_tflist, new_tflist, "dashboard/app.js TFLIST")
    edits += 1

    old_tf_name = "const TF_NAME = {'5':'5м', '15':'15м', '60':'1ч', '240':'4ч', '1440':'Д'};"
    new_tf_name = "const TF_NAME = {'1':'1м', '3':'3м', '5':'5м', '15':'15м', '60':'1ч', '240':'4ч', '1440':'Д', '10080':'Н'};"
    patch_file(p, old_tf_name, new_tf_name, "dashboard/app.js TF_NAME")
    edits += 1

    old_base = "const ladder = ['5m','15m','1h','4h','1D'], base = {'5':0,'15':1,'60':2,'240':3,'1440':4}[state.tf] || 0;"
    new_base = "const ladder = ['5m','15m','1h','4h','1D'], base = {'1':0,'3':0,'5':0,'15':1,'60':2,'240':3,'1440':4,'10080':4}[state.tf] || 0;"
    patch_file(p, old_base, new_base, "dashboard/app.js base")
    edits += 1

    # 7. tests/ui_test.py
    p = ROOT / "tests" / "ui_test.py"
    old_ui_tf = 'for tf in ("5", "15", "60", "240", "1440"):'
    new_ui_tf = 'for tf in ("1", "3", "5", "15", "60", "240", "1440", "10080"):'
    patch_file(p, old_ui_tf, new_ui_tf, "tests/ui_test.py all_symbols_and_tfs")
    edits += 1

    print(f"patched {edits} edits")

if __name__ == "__main__":
    main()
```