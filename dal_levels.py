#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DAL — Dynamic Algorithmic Levels
================================
Считает 18 уровней (6 семейств × VAH/POC/VAL) по данным Bybit и собирает
самодостаточную HTML-страницу с графиком TradingView Lightweight Charts.

Семейства (профиль объёма на календарных периодах, границы по UTC):
    tW     — текущая неделя (развивающийся профиль, Пн 00:00 UTC → сейчас)
    XWv    — прошлая закрытая неделя
    pXWv   — неделя −2
    2pXWv  — неделя −3
    XDv    — прошлый закрытый день (00:00–24:00 UTC)
    eXDv   — день −2

ИСТОЧНИК ДАННЫХ — 1-минутные свечи Bybit.
Тики проверялись и оказались ХУЖЕ: на выборке из 24 скриншотов тиковый
профиль дал среднюю ошибку 33 $, минутный — 23 $. Причина в том, что
оригинальный индикатор размазывает объём бара по его диапазону [low, high],
и это сглаживание — часть алгоритма, а не потеря точности.

Запуск:
    python3 dal_levels.py                      # всё по умолчанию
    python3 dal_levels.py --print              # только числа в консоль
    python3 dal_levels.py --days 31 --out my.html
    python3 dal_levels.py --symbols BTCUSDT ETHUSDT

Повторные запуски быстрые: минутки кэшируются в ./dal_cache/, докачиваются
только новые свечи.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.request

import numpy as np

try:
    from dal_tools import build_tools
except ImportError:                                     # noqa: BLE001
    build_tools = None

UTC = dt.timezone.utc
API = "https://api.bybit.com/v5"
LIB_URL = "https://unpkg.com/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"

DAY_MS = 86_400_000
WEEK_MS = 7 * DAY_MS

DEFAULT_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "XAUUSDT"]

# Таймфреймы графика: подпись -> минут
CHART_TFS = [("1m", 1), ("3m", 3), ("5m", 5), ("15m", 15), ("1h", 60), ("4h", 240), ("1D", 1440), ("1W", 10080)]
# сколько баров каждого ТФ класть в HTML
TF_BARS = {1: 900, 3: 900, 5: 900, 15: 900, 60: 800, 240: 400, 1440: 400, 10080: 300}

FAMILIES = ["tW", "XWv", "pXWv", "2pXWv", "XDv", "eXDv"]
FAMILY_TITLE = {
    "tW": "текущая неделя",
    "XWv": "прошлая неделя",
    "pXWv": "неделя −2",
    "2pXWv": "неделя −3",
    "XDv": "прошлый день",
    "eXDv": "день −2",
}

COLORS = {"VAH": "#8800CC", "POC": "#CC0000", "VAL": "#1A1A1A"}


# ════════════════════════════════════════════════════════════════════════
#  HTTP
# ════════════════════════════════════════════════════════════════════════
def http_json(url: str, retries: int = 5, timeout: int = 40) -> dict:
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "dal-levels/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except Exception as exc:                       # noqa: BLE001
            last = exc
            time.sleep(1.2 * (attempt + 1))
    raise RuntimeError(f"не удалось получить {url}: {last}")


def http_bytes(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "dal-levels/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    if r.headers.get("Content-Encoding") == "gzip":
        data = gzip.decompress(data)
    return data


# ════════════════════════════════════════════════════════════════════════
#  Загрузка минуток с кэшем
# ════════════════════════════════════════════════════════════════════════
def fetch_1m(symbol: str, start_ms: int, end_ms: int, verbose: bool = True) -> np.ndarray:
    """Качает 1m свечи [start_ms, end_ms). Возвращает (N, 6): ts,o,h,l,c,v."""
    seen: dict[int, list[float]] = {}
    cursor = end_ms
    pages = 0
    while cursor > start_ms:
        url = (f"{API}/market/kline?category=linear&symbol={symbol}"
               f"&interval=1&start={start_ms}&end={cursor}&limit=1000")
        res = http_json(url)
        rows = res.get("result", {}).get("list", [])
        if not rows:
            # Пустая страница бывает и при разрыве связи, и в конце истории.
            # Раньше цикл просто обрывался — и функция молча возвращала
            # обрезанную историю, из-за чего старшие периоды считались неверно.
            # Проверяем: действительно ли дальше данных нет.
            ok = False
            for _ in range(3):
                time.sleep(1.0)
                res = http_json(url)
                rows = res.get("result", {}).get("list", [])
                if rows:
                    ok = True
                    break
            if not ok:
                if verbose:
                    print(f"      ! {symbol}: нет данных до "
                          f"{dt.datetime.fromtimestamp(cursor / 1000, UTC):%d.%m %H:%M}, "
                          f"история обрезана", flush=True)
                break
        for r in rows:
            seen[int(r[0])] = [float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])]
        oldest = min(int(r[0]) for r in rows)
        if oldest >= cursor:
            break
        cursor = oldest - 1
        pages += 1
        if verbose and pages % 10 == 0:
            print(f"      … {len(seen):,} свечей", end="\r", flush=True)
        time.sleep(0.08)
    if not seen:
        return np.empty((0, 6))
    keys = sorted(seen)
    return np.array([[k, *seen[k]] for k in keys], dtype=float)


def load_klines(symbol: str, days: int, cache_dir: str, verbose: bool = True) -> np.ndarray:
    """Минутки за последние `days` суток, с докачкой через кэш."""
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"{symbol}_1m.npz")
    now = int(time.time() * 1000)
    want_from = now - (days + 2) * DAY_MS

    cached = np.empty((0, 6))
    if os.path.exists(path):
        try:
            cached = np.load(path)["k"]
        except Exception:                               # noqa: BLE001
            cached = np.empty((0, 6))

    if len(cached):
        gap_from = int(cached[-1, 0]) + 60_000
        if gap_from < now:
            if verbose:
                print(f"  [{symbol}] кэш: {len(cached):,} свечей, докачиваю с "
                      f"{dt.datetime.fromtimestamp(gap_from / 1000, UTC):%d.%m %H:%M}")
            fresh = fetch_1m(symbol, gap_from, now, verbose)
            if len(fresh):
                cached = np.vstack([cached, fresh])
        # нет ли дыры в начале
        if int(cached[0, 0]) > want_from + 2 * 60_000:
            if verbose:
                print(f"  [{symbol}] добираю историю назад")
            older = fetch_1m(symbol, want_from, int(cached[0, 0]) - 1, verbose)
            if len(older):
                cached = np.vstack([older, cached])
    else:
        if verbose:
            print(f"  [{symbol}] кэша нет, качаю {days} дней минуток…")
        cached = fetch_1m(symbol, want_from, now, verbose)

    if len(cached):
        _, uniq = np.unique(cached[:, 0], return_index=True)
        cached = cached[uniq]          # np.unique: индексы уже в порядке времени
        # Дыры внутри кэша (так в BTC пропали 3–11.11, пока API молча отдавал
        # пустые страницы) — докачиваем. Короткие паузы торгов не трогаем.
        gaps = np.nonzero(np.diff(cached[:, 0]) > 30 * 60_000)[0]
        gaps = gaps[cached[gaps, 0] >= want_from]
        patched = []
        for i in gaps[:20]:
            a, b = int(cached[i, 0]) + 60_000, int(cached[i + 1, 0]) - 60_000
            if verbose:
                print(f"  [{symbol}] дыра {dt.datetime.fromtimestamp(a / 1000, UTC):%d.%m %H:%M} – "
                      f"{dt.datetime.fromtimestamp(b / 1000, UTC):%d.%m %H:%M}, докачиваю")
            part = fetch_1m(symbol, a, b, verbose)
            if len(part):
                patched.append(part)
        if patched:
            cached = np.vstack([cached] + patched)
            _, uniq = np.unique(cached[:, 0], return_index=True)
            cached = cached[uniq]          # np.unique: индексы уже в порядке времени
        np.savez_compressed(path, k=cached)
        cached = cached[cached[:, 0] >= want_from]
    if verbose:
        print(f"  [{symbol}] готово: {len(cached):,} минуток            ")
    return cached



def fetch_daily(symbol: str, bars: int = 400) -> list[dict]:
    """Дневные свечи прямо с биржи: в 1m-кэше истории на 1D не хватает."""
    now = int(time.time() * 1000)
    url = (f"{API}/market/kline?category=linear&symbol={symbol}"
           f"&interval=D&end={now}&limit={min(bars, 1000)}")
    try:
        rows = http_json(url).get("result", {}).get("list", [])
    except Exception:                                   # noqa: BLE001
        return []
    rows = sorted(rows, key=lambda r: int(r[0]))
    return [{"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]),
             "low": float(r[3]), "close": float(r[4])} for r in rows]


def fetch_klines(symbol: str, interval: str = "240", bars: int = 1000) -> np.ndarray:
    """Свечи ТФ прямо с биржи (для 4h-зон интереса нужно ~полгода истории)."""
    now = int(time.time() * 1000)
    url = (f"{API}/market/kline?category=linear&symbol={symbol}"
           f"&interval={interval}&end={now}&limit={min(bars, 1000)}")
    try:
        rows = http_json(url).get("result", {}).get("list", [])
    except Exception:                                   # noqa: BLE001
        return np.empty((0, 6))
    rows = sorted(rows, key=lambda r: int(r[0]))
    return np.array([[int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])]
                     for r in rows], dtype=float) if rows else np.empty((0, 6))


def fetch_tick_size(symbol: str) -> float:
    try:
        res = http_json(f"{API}/market/instruments-info?category=linear&symbol={symbol}")
        lst = res.get("result", {}).get("list", [])
        if lst:
            return float(lst[0]["priceFilter"]["tickSize"])
    except Exception:                                   # noqa: BLE001
        pass
    return 0.01


# ════════════════════════════════════════════════════════════════════════
#  Профиль объёма
# ════════════════════════════════════════════════════════════════════════
def volume_profile(high: np.ndarray, low: np.ndarray, vol: np.ndarray,
                   rows: int, va_pct: float, centre: bool = True):
    """
    Классический Volume Profile: объём каждого бара равномерно размазывается
    по его диапазону [low, high]; зона стоимости растёт от POC в сторону
    большего соседнего объёма.
    Возвращает (poc, vah, val) или (None, None, None).
    """
    if len(high) < 3:
        return None, None, None
    top, bot = float(high.max()), float(low.min())
    span = top - bot
    if span <= 0:
        return None, None, None

    step = span / rows
    hist = np.zeros(rows)

    kl = np.clip(((low - bot) / step).astype(int), 0, rows - 1)
    kh = np.clip(((high - bot) / step).astype(int), 0, rows - 1)

    same = kl == kh
    np.add.at(hist, kl[same], vol[same])

    for i in np.nonzero(~same)[0]:
        rng = high[i] - low[i]
        for k in range(kl[i], kh[i] + 1):
            e_lo = bot + step * k
            ov = min(high[i], e_lo + step) - max(low[i], e_lo)
            if ov > 0:
                hist[k] += vol[i] * ov / rng

    kp = int(hist.argmax())
    poc = bot + step * (kp + 0.5)

    target = hist.sum() * va_pct / 100.0
    lo = hi = kp
    cum = hist[kp]
    while cum < target:
        g_lo = hist[lo - 1] if lo > 0 else -1.0
        g_hi = hist[hi + 1] if hi < rows - 1 else -1.0
        if g_lo < 0 and g_hi < 0:
            break
        if g_hi >= g_lo:
            hi += 1
            cum += hist[hi]
        else:
            lo -= 1
            cum += hist[lo]

    pad = 0.5 if centre else 1.0
    vah = bot + step * (hi + pad)
    val = bot + step * (lo + 1.0 - pad)
    return poc, vah, val


def periods(now_ms: int) -> dict[str, tuple[int, int]]:
    """Границы шести периодов по UTC."""
    d = dt.datetime.fromtimestamp(now_ms / 1000, UTC)
    day_start = int(dt.datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp() * 1000)
    week_start = day_start - d.weekday() * DAY_MS
    return {
        "tW":    (week_start,               now_ms),
        "XWv":   (week_start - WEEK_MS,     week_start),
        "pXWv":  (week_start - 2 * WEEK_MS, week_start - WEEK_MS),
        "2pXWv": (week_start - 3 * WEEK_MS, week_start - 2 * WEEK_MS),
        "XDv":   (day_start - DAY_MS,       day_start),
        "eXDv":  (day_start - 2 * DAY_MS,   day_start - DAY_MS),
    }


def compute_levels(k: np.ndarray, now_ms: int, rows: int, va_pct: float, centre: bool) -> dict:
    """18 уровней + метаданные о покрытии данными."""
    ts, high, low, vol = k[:, 0], k[:, 2], k[:, 3], k[:, 5]
    buf_start = int(ts[0]) if len(ts) else now_ms
    out = {}
    for name, (t0, t1) in periods(now_ms).items():
        i0 = int(np.searchsorted(ts, t0, "left"))
        i1 = int(np.searchsorted(ts, t1, "left"))
        poc, vah, val = volume_profile(high[i0:i1], low[i0:i1], vol[i0:i1], rows, va_pct, centre)
        out[name] = {
            "VAH": vah, "POC": poc, "VAL": val,
            "from": t0, "to": t1,
            "bars": i1 - i0,
            "complete": bool(buf_start <= t0 and poc is not None),
        }
    return out


# ════════════════════════════════════════════════════════════════════════
#  Агрегация минуток в свечи графика
# ════════════════════════════════════════════════════════════════════════
def resample(k: np.ndarray, minutes: int, limit: int) -> list[dict]:
    if not len(k):
        return []
    step = minutes * 60_000
    bucket = (k[:, 0] // step * step).astype(np.int64)
    # границы групп
    edges = np.nonzero(np.diff(bucket))[0] + 1
    starts = np.concatenate([[0], edges])
    ends = np.concatenate([edges, [len(k)]])
    if len(starts) > limit:
        starts, ends = starts[-limit:], ends[-limit:]
    out = []
    for s, e in zip(starts, ends):
        out.append({
            "time": int(bucket[s] // 1000),
            "open": float(k[s, 1]),
            "high": float(k[s:e, 2].max()),
            "low": float(k[s:e, 3].min()),
            "close": float(k[e - 1, 4]),
            "volume": float(k[s:e, 5].sum()),
        })
    return out


# ════════════════════════════════════════════════════════════════════════
#  HTML
# ════════════════════════════════════════════════════════════════════════
def get_lib(cache_dir: str, refresh: bool = False) -> str:
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, "lightweight-charts.js")
    if refresh or not os.path.exists(path):
        print("  скачиваю Lightweight Charts…")
        data = http_bytes(LIB_URL)
        with open(path, "wb") as f:
            f.write(data)
    with open(path, encoding="utf-8") as f:
        return f.read()


HTML_TEMPLATE = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DAL Levels</title>
<style>
  :root{
    --bg:#ffffff; --fg:#131722; --muted:#787b86; --line:#e0e3eb;
    --panel:#f8f9fd; --accent:#2962ff;
  }
  *{box-sizing:border-box}
  body{margin:0;font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
       background:var(--bg);color:var(--fg)}
  header{display:flex;flex-wrap:wrap;align-items:center;gap:16px;
         padding:10px 16px;border-bottom:1px solid var(--line)}
  .brand{font-weight:600;letter-spacing:.2px;white-space:nowrap}
  .brand span{color:var(--muted);font-weight:400;font-size:12px}
  .group{display:flex;gap:4px;flex-wrap:wrap}
  .pill{border:1px solid var(--line);background:#fff;color:var(--fg);
        padding:5px 11px;border-radius:6px;cursor:pointer;font-size:13px;white-space:nowrap}
  .pill:hover{border-color:#c3c7d1}
  .pill.on{background:var(--accent);border-color:var(--accent);color:#fff}
  .spacer{flex:1}
  .stamp{color:var(--muted);font-size:12px;white-space:nowrap}
  main{display:flex;height:calc(100vh - 53px);min-height:420px}
  #chartWrap{flex:1;min-width:0;position:relative}
  #chart{position:absolute;inset:0}
  #ov{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;z-index:5}
  aside{width:290px;border-left:1px solid var(--line);background:var(--panel);
        overflow-y:auto;padding:12px}
  .card{background:#fff;border:1px solid var(--line);border-radius:8px;
        padding:9px 10px;margin-bottom:8px}
  .card.off{opacity:.45}
  .card-top{display:flex;align-items:center;gap:8px;cursor:pointer;user-select:none}
  .card-top b{font-size:13px}
  .card-top small{color:var(--muted);font-weight:400;font-size:11px;margin-left:auto;text-align:right}
  .rowline{display:flex;justify-content:space-between;align-items:baseline;
           font-variant-numeric:tabular-nums;margin-top:4px;font-size:13px}
  .rowline i{font-style:normal;font-size:11px;letter-spacing:.4px}
  .warn{color:#c62828;font-size:11px;margin-top:5px}
  .legend{color:var(--muted);font-size:11px;margin:2px 0 10px}
  input[type=checkbox]{accent-color:var(--accent);margin:0}
  @media (max-width:820px){
    main{flex-direction:column;height:auto}
    #chartWrap{height:62vh;flex:none}
    aside{width:auto;border-left:none;border-top:1px solid var(--line)}
  }
</style>
</head>
<body>
<header>
  <div class="brand">DAL Levels <span>· Bybit perp</span></div>
  <div class="group" id="symbols"></div>
  <div class="group" id="tfs"></div>
  <div class="spacer"></div>
  <div class="stamp" id="stamp"></div>
</header>
<main>
  <div id="chartWrap"><div id="chart"></div><canvas id="ov"></canvas></div>
  <aside>
    <div class="legend" style="margin-top:0"><b style="color:var(--fg)">Уровни DAL</b></div>
    <div class="group" style="margin-bottom:6px">
      <button class="pill on" data-ln="VAH">VAH</button>
      <button class="pill on" data-ln="POC">POC</button>
      <button class="pill on" data-ln="VAL">VAL</button>
    </div>
    <div class="group" style="margin-bottom:10px">
      <button class="pill on" id="axisBtn">подписи на шкале</button>
      <button class="pill" id="allBtn">снять все</button>
    </div>
    <div class="legend"><b style="color:var(--fg)">Разметка Smart Money</b></div>
    <div class="group" style="margin-bottom:6px">
      <button class="pill on" data-zk="OB">OB</button>
      <button class="pill on" data-zk="FVG">FVG</button>
      <button class="pill on" data-fib="1">Fib</button>
      <button class="pill on" data-ote="1">OTE</button>
      <button class="pill on" data-sess="1">PDH/PDL</button>
    </div>
    <div class="group" style="margin-bottom:10px">
      <button class="pill on" data-ztf="1D">1D</button>
      <button class="pill on" data-ztf="4h">4h</button>
      <button class="pill on" data-ztf="1h">1h</button>
      <button class="pill" data-ztf="15m">15m</button>
    </div>
    <div class="legend"><b style="color:var(--fg)">Вид</b></div>
    <div class="group" style="margin-bottom:6px">
      <button class="pill" id="upBtn">график ↑</button>
      <button class="pill" id="downBtn">график ↓</button>
      <button class="pill on" id="autoBtn">авто</button>
    </div>
    <div class="legend" style="margin-top:0">Shift + колесо или Shift + перетаскивание — двигать график по вертикали.</div>
    <div class="legend">Профиль объёма, зона стоимости __VA__ %, __ROWS__ корзин. Периоды по UTC.</div>
    <div id="cards"></div>
    <div id="fibBox"></div>
  </aside>
</main>

<script>__LIB__</script>
<script>
const DATA = __DATA__;
const COLORS = __COLORS__;
const FAMILIES = __FAMILIES__;
const TITLES = __TITLES__;

const state = {
  sym: Object.keys(DATA)[0],
  tf: "__DEFTF__",
  fam: Object.fromEntries(FAMILIES.map(f => [f, true])),
  ln:  {VAH:true, POC:true, VAL:true},
  axis: true,
  zk:  {OB:true, FVG:true},
  ztf: {'1D':true, '4h':true, '1h':true, '15m':false},
  fib: true, ote: true, sess: true
};

const el = id => document.getElementById(id);
document.getElementById('stamp').textContent = 'обновлено ' + __STAMP__;

const chart = LightweightCharts.createChart(el('chart'), {
  layout:{background:{color:'#fff'}, textColor:'#131722', fontSize:12},
  grid:{vertLines:{color:'#f0f3fa'}, horzLines:{color:'#f0f3fa'}},
  rightPriceScale:{borderColor:'#e0e3eb', scaleMargins:{top:.08, bottom:.08}},
  timeScale:{borderColor:'#e0e3eb', timeVisible:true, secondsVisible:false},
  crosshair:{mode:LightweightCharts.CrosshairMode.Normal},
  localization:{locale:'ru-RU'}
});

let series = null, priceLines = [], zoneSeries = [], zoneLabels = [];
let priceView = null;   // {min,max} — ручное окно цены; null = авто

function fmt(v, d){ return v==null ? '—' : v.toLocaleString('ru-RU',{minimumFractionDigits:d, maximumFractionDigits:d}); }

function buildSeries(){
  zoneSeries.forEach(s => { try { chart.removeSeries(s); } catch(e){} });
  zoneSeries = []; zoneLabels = [];
  if (series) chart.removeSeries(series);
  priceView = null;
  const d = DATA[state.sym];
  series = chart.addCandlestickSeries({
    upColor:'#089981', downColor:'#f23645',
    borderUpColor:'#089981', borderDownColor:'#f23645',
    wickUpColor:'#089981', wickDownColor:'#f23645',
    priceFormat:{type:'price', precision:d.precision, minMove:d.minMove},
    autoscaleInfoProvider: original => priceView
      ? {priceRange: {minValue: priceView.min, maxValue: priceView.max}}
      : original()
  });
  series.setData(d.candles[state.tf] || []);
  priceLines = [];
  drawLevels();
  chart.timeScale().fitContent();
}

function addLine(price, color, title, style, axisLbl){
  if (price == null) return;
  priceLines.push(series.createPriceLine({
    price, color, lineWidth: 1,
    lineStyle: style === undefined ? LightweightCharts.LineStyle.Solid : style,
    axisLabelVisible: axisLbl === undefined ? state.axis : (axisLbl && state.axis), title
  }));
}

function drawLevels(){
  priceLines.forEach(l => series.removePriceLine(l));
  priceLines = [];
  const d = DATA[state.sym], lv = d.levels;
  FAMILIES.forEach(f => {
    if (!state.fam[f] || !lv[f].complete) return;
    ['VAH','POC','VAL'].forEach(k => {
      if (state.ln[k]) addLine(lv[f][k], COLORS[k], f);
    });
  });
  const T = d.tools || {};
  drawOverlay();
}

const TRANSP = 'rgba(0,0,0,0)';

// Прямоугольник = baseline-серия: заливка между линией (верх зоны) и baseValue (низ).
function addBox(t0, t1, lo, hi, fill, border){
  const s = chart.addBaselineSeries({
    baseValue: {type: 'price', price: lo},
    topLineColor: border || TRANSP, bottomLineColor: TRANSP,
    topFillColor1: fill, topFillColor2: fill,
    bottomFillColor1: TRANSP, bottomFillColor2: TRANSP,
    lineWidth: 1, priceLineVisible: false, lastValueVisible: false,
    crosshairMarkerVisible: false,
    autoscaleInfoProvider: () => null
  });
  s.setData([{time: t0, value: hi}, {time: t1, value: hi}]);
  zoneSeries.push(s);
}

// Подписи поверх графика: зоны — по центру своего прямоугольника,
// уровни фибо — у правого конца линии с ценой в скобках (как в разметке трейдера).
let labelItems = [];
function zoneLabel(t0, lo, hi, color, text){ labelItems.push({type:'zone', t0, lo, hi, color, text}); }
function lineLabel(price, color, text){ labelItems.push({type:'line', price, color, text}); }

function pill(ctx, x, y, text, color, align){
  const tw = ctx.measureText(text).width;
  const left = align === 'center' ? x - tw / 2 : x;
  ctx.fillStyle = 'rgba(255,255,255,.93)';
  ctx.fillRect(left - 4, y - 7, tw + 8, 14);
  ctx.fillStyle = color;
  ctx.textAlign = align === 'center' ? 'center' : 'left';
  ctx.fillText(text, align === 'center' ? x : left, y);
}

function paintLabels(){
  const cv = el('ov'), host = el('chartWrap'); if (!cv || !host) return;
  const ctx = cv.getContext('2d');
  const w = host.clientWidth, h = host.clientHeight, dpr = window.devicePixelRatio || 1;
  if (w < 2 || h < 2) return;
  cv.style.width = w + 'px'; cv.style.height = h + 'px';
  cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  if (!series) return;
  const ts = chart.timeScale();
  let plotW = ts.width ? ts.width() : w;
  try {
    const sw = chart.priceScale('right').width();
    if (sw > 0 && plotW > w - sw) plotW = w - sw;
  } catch(e){}
  plotW = Math.max(40, plotW - 26);          // запас, чтобы подписи не лезли на шкалу
  const d = DATA[state.sym], T = d.tools || {};
  const yOf = p => series.priceToCoordinate(p);
  const xOf = t => { const x = ts.timeToCoordinate(t); return x == null ? null : x; };
  ctx.font = '600 10px -apple-system,Segoe UI,Roboto,sans-serif';
  ctx.textBaseline = 'middle';

  // ───── сетки Фибоначчи: как инструмент TradingView ─────
  const FIBKEYS = ['0','0.236','0.382','0.5','0.618','0.705','0.786','0.86','1','-0.18','-0.27','-0.618'];
  const fibGrids = [];
  if (state.fib && T.fib_main) fibGrids.push([T.fib_main, '#1565c0', 1.6]);
  if (state.fib && T.fib_corr) fibGrids.push([T.fib_corr, '#8e24aa', 1.0]);

  fibGrids.forEach(([F, col, lw]) => {
    let x0 = xOf(F.t0); if (x0 == null) x0 = 0;
    x0 = Math.max(0, Math.min(plotW, x0));
    if (x0 > plotW - 40) return;
    const y0 = yOf(F.p0), y1 = yOf(F.p1);
    // подписи ставим сразу за «ногой» импульса, а не у правого края:
    // так они не налезают на метки уровней объёма на ценовой шкале
    let xEnd = xOf(F.t1); if (xEnd == null) xEnd = x0;
    xEnd = Math.max(0, Math.min(plotW, xEnd));
    const labelX = Math.max(4, Math.min(plotW - 130, Math.max(x0, xEnd) + 10));
    const usedY = [];   // подписи одной сетки не должны слипаться

    // полоса OTE 0.618–0.786
    if (state.ote && F.ote){
      const a = yOf(F.ote[0]), b = yOf(F.ote[1]);
      if (a != null && b != null){
        ctx.fillStyle = col === '#1565c0' ? 'rgba(21,101,192,.10)' : 'rgba(142,36,170,.09)';
        ctx.fillRect(x0, Math.min(a,b), plotW - x0, Math.abs(b - a));
      }
    }
    // горизонтали сетки от якоря вправо
    FIBKEYS.forEach(kk => {
      const p = F.levels[kk]; if (p == null) return;
      const y = yOf(p); if (y == null || y < 2 || y > h - 2) return;
      const isEdge = (kk === '0' || kk === '1');
      const isOte  = (kk === '0.618' || kk === '0.705' || kk === '0.786');
      const isExt  = kk.startsWith('-');
      ctx.strokeStyle = isExt ? 'rgba(230,81,0,.75)'
                      : isEdge ? col
                      : isOte ? col : 'rgba(150,150,150,.6)';
      ctx.lineWidth = isEdge ? lw : (isOte ? lw * 0.8 : 0.8);
      ctx.setLineDash(isEdge ? [] : (isOte ? [] : [3,3]));
      ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(plotW, y); ctx.stroke();
      ctx.setLineDash([]);
      if (isEdge || isOte || isExt){
        // если уровни сетки легли слишком плотно — подписываем только то,
        // что читается, чтобы не плодить кашу
        if (usedY.some(u => Math.abs(u - y) < 12)) return;
        usedY.push(y);
        pill(ctx, labelX, y, kk + ' (' + fmt(p, d.precision) + ')',
             isExt ? '#e65100' : col, 'left');
      }
    });
    // «нога» импульса: диагональ от 0 к 1 — видно, на что натянута сетка
    if (y0 != null && y1 != null){
      let xa = xOf(F.t1); if (xa == null) xa = plotW;
      xa = Math.max(0, Math.min(plotW, xa));
      ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.setLineDash([5,4]);
      ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(xa, y1); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = col;
      [[x0,y0],[xa,y1]].forEach(([px,py]) => {
        ctx.beginPath(); ctx.arc(px, py, 3, 0, 6.3); ctx.fill();
      });
      const mid = (y0 + y1) / 2;
      if (Math.abs(y1 - y0) < 26) return;   // нога схлопнулась — подпись не лепим
      const rtxt = ({main:'осн', against:'встр', with:'попут', fresh:'свеж'}[F.role] || F.role) + ' ' + F.tf;
      const rw = ctx.measureText(rtxt).width;
      pill(ctx, Math.max(2, Math.min(x0, xEnd) - rw - 8), mid, rtxt, col, 'left');
    }
  });

  // ───── PDH/PDL/PWH/PWL и открытия: короткий отрезок от вершины ─────
  if (state.sess && T.sessions){
    Object.keys(T.sessions).forEach(key => {
      const it = T.sessions[key];
      const y = yOf(it.price); if (y == null || y < 8 || y > h - 8) return;
      let xs = xOf(it.t); if (xs == null) xs = 0;
      xs = Math.max(0, Math.min(plotW - 60, xs));
      const col = key.indexOf('OPEN') >= 0 ? '#6a1b9a' : '#37474f';
      ctx.strokeStyle = col; ctx.lineWidth = 1; ctx.setLineDash([2,3]);
      ctx.beginPath(); ctx.moveTo(xs, y); ctx.lineTo(Math.min(plotW, xs + 140), y); ctx.stroke();
      ctx.setLineDash([]);
      pill(ctx, Math.min(plotW - 52, xs + 146), y, key, col, 'left');
    });
  }

  // --- зоны: текст в середине прямоугольника ---
  const usedZ = [], zoneBoxes = [];
  labelItems.filter(i => i.type === 'zone').forEach(it => {
    const yh = series.priceToCoordinate(it.hi), yl = series.priceToCoordinate(it.lo);
    if (yh == null || yl == null) return;
    let x1 = ts.timeToCoordinate(it.t0);
    if (x1 == null) x1 = 0;
    x1 = Math.max(0, x1);
    if (x1 > plotW - 24) return;
    const cx = (x1 + plotW) / 2;
    const band = Math.abs(yl - yh);
    let y = band >= 15 ? (yh + yl) / 2 : Math.min(yh, yl) - 9;
    const key = Math.round(cx / 40);
    while (usedZ.some(u => u.k === key && Math.abs(u.y - y) < 13)) y += 13;
    if (y < 8 || y > h - 8) return;
    usedZ.push({k: key, y});
    const tw0 = ctx.measureText(it.text).width;
    zoneBoxes.push({x1: cx - tw0 / 2 - 4, y});
    pill(ctx, cx, y, it.text, it.color, 'center');
  });

  // --- фибо: у правого конца линии, с ценой ---
  const usedL = [];
  labelItems.filter(i => i.type === 'line').forEach(it => {
    const y0 = series.priceToCoordinate(it.price);
    if (y0 == null) return;
    const tw = ctx.measureText(it.text).width;
    const x = Math.max(6, plotW - tw - 8);
    let y = y0;
    const hit = yy => usedL.some(u => Math.abs(u - yy) < 13) ||
                      zoneBoxes.some(b => b.x1 > x - tw && Math.abs(b.y - yy) < 13);
    let guard = 0;
    while (hit(y) && guard++ < 8) y += 13;
    if (y < 8 || y > h - 8) return;
    usedL.push(y);
    pill(ctx, x, y, it.text, it.color, 'left');
  });
}

function drawOverlay(){
  zoneSeries.forEach(s => { try { chart.removeSeries(s); } catch(e){} });
  zoneSeries = [];
  labelItems = [];
  if (!series) { paintLabels(); return; }
  const d = DATA[state.sym], T = d.tools || {};
  const cd = d.candles[state.tf] || [];
  if (!cd.length) return;
  const t0 = cd[0].time, t1 = cd[cd.length - 1].time;

  (T.zones || []).forEach(z => {
    if (!state.zk[z.kind] || !state.ztf[z.tf]) return;
    const start = Math.max(z.t, t0);
    if (start >= t1) return;
    const fill = z.kind === 'OB' ? 'rgba(255,213,79,.38)'
               : (z.side === 'up' ? 'rgba(0,150,136,.15)' : 'rgba(239,83,80,.15)');
    const border = z.kind === 'OB' ? '#1565c0' : '#6b8cb5';
    addBox(start, t1, z.lo, z.hi, fill, TRANSP);
    zoneLabel(start, z.lo, z.hi, border, z.kind + ' ' + z.tf + (z.side === 'up' ? ' ↑' : ' ↓'));
  });
  paintLabels();
}


// ───── вертикальное перемещение графика ─────
function paneH(){ return Math.max(1, el('chart').clientHeight); }

function curRange(){
  if (!series) return null;
  const a = series.coordinateToPrice(0), b = series.coordinateToPrice(paneH());
  if (a == null || b == null) return null;
  return {min: Math.min(a, b), max: Math.max(a, b)};
}

function applyScale(){          // новая функция-провайдер = гарантированный пересчёт
  if (!series) return;
  const v = priceView;
  series.applyOptions({
    autoscaleInfoProvider: original => v
      ? {priceRange: {minValue: v.min, maxValue: v.max}}
      : original()
  });
}

function nudge(dPx){            // dPx > 0 — содержимое едет вниз
  const r = priceView || curRange();
  if (!r) return;
  const step = (r.max - r.min) / paneH() * dPx;
  priceView = {min: r.min + step, max: r.max + step};
  applyScale();
  paintLabels();
  syncAutoBtn();
}

function resetView(){
  priceView = null;
  applyScale();
  paintLabels();
  syncAutoBtn();
}

function syncAutoBtn(){
  const b = el('autoBtn');
  if (b) b.classList.toggle('on', priceView === null);
}

function bindVerticalPan(){
  const host = el('chartWrap');
  if (!host) return;
  // Shift + колесо — плавный сдвиг
  host.addEventListener('wheel', e => {
    if (!e.shiftKey) return;
    e.preventDefault(); e.stopPropagation();
    nudge(e.deltaY * 0.6);
  }, {passive: false, capture: true});
  // Shift + перетаскивание — перехватываем до графика, горизонтальный драг не трогаем
  host.addEventListener('mousedown', e => {
    if (!e.shiftKey || e.button !== 0) return;
    e.preventDefault(); e.stopPropagation();
    let last = e.clientY;
    host.style.cursor = 'ns-resize';
    const mv = ev => { nudge(ev.clientY - last); last = ev.clientY; };
    const up = () => {
      host.style.cursor = '';
      window.removeEventListener('mousemove', mv);
      window.removeEventListener('mouseup', up);
    };
    window.addEventListener('mousemove', mv);
    window.addEventListener('mouseup', up);
  }, true);
}

function renderHeader(){
  const sw = el('symbols'); sw.innerHTML = '';
  Object.keys(DATA).forEach(s => {
    const b = document.createElement('button');
    b.className = 'pill' + (s === state.sym ? ' on' : '');
    b.textContent = DATA[s].label;
    b.onclick = () => { state.sym = s; renderHeader(); renderCards(); buildSeries(); };
    sw.appendChild(b);
  });
  const tw = el('tfs'); tw.innerHTML = '';
  __TFLIST__.forEach(([label, key]) => {
    const b = document.createElement('button');
    b.className = 'pill' + (key === state.tf ? ' on' : '');
    b.textContent = label;
    b.onclick = () => { state.tf = key; renderHeader(); buildSeries(); };
    tw.appendChild(b);
  });
}

function renderCards(){
  const d = DATA[state.sym], box = el('cards');
  box.innerHTML = '';
  FAMILIES.forEach(f => {
    const lv = d.levels[f];
    const card = document.createElement('div');
    card.className = 'card' + (state.fam[f] ? '' : ' off');

    const top = document.createElement('div');
    top.className = 'card-top';
    const cb = document.createElement('input');
    cb.type = 'checkbox'; cb.checked = state.fam[f];
    cb.onclick = e => { e.stopPropagation(); state.fam[f] = cb.checked; renderCards(); drawLevels(); };
    const name = document.createElement('b'); name.textContent = f;
    const sub = document.createElement('small'); sub.innerHTML = TITLES[f] + '<br>' + lv.span;
    top.append(cb, name, sub);
    top.onclick = () => { state.fam[f] = !state.fam[f]; renderCards(); drawLevels(); };
    card.appendChild(top);

    if (lv.complete){
      ['VAH','POC','VAL'].forEach(k => {
        const r = document.createElement('div'); r.className = 'rowline';
        r.innerHTML = '<i style="color:' + COLORS[k] + '">' + k + '</i><span>' +
                      fmt(lv[k], d.precision) + '</span>';
        card.appendChild(r);
      });
    } else {
      const w = document.createElement('div'); w.className = 'warn';
      w.textContent = 'недостаточно данных за период';
      card.appendChild(w);
    }
    box.appendChild(card);
  });
}

document.querySelectorAll('[data-ln]').forEach(b => {
  b.onclick = () => {
    const k = b.dataset.ln;
    state.ln[k] = !state.ln[k];
    b.classList.toggle('on', state.ln[k]);
    drawLevels();
  };
});

el('axisBtn').onclick = e => {
  state.axis = !state.axis;
  e.target.classList.toggle('on', state.axis);
  drawLevels();
};

el('allBtn').onclick = e => {
  const anyOn = FAMILIES.some(f => state.fam[f]);
  FAMILIES.forEach(f => state.fam[f] = !anyOn);
  e.target.textContent = anyOn ? 'включить все' : 'снять все';
  renderCards(); drawLevels();
};

document.querySelectorAll('[data-zk]').forEach(b => {
  b.onclick = () => { const k=b.dataset.zk; state.zk[k]=!state.zk[k]; b.classList.toggle('on',state.zk[k]); drawOverlay(); };
});
document.querySelectorAll('[data-ztf]').forEach(b => {
  b.onclick = () => { const k=b.dataset.ztf; state.ztf[k]=!state.ztf[k]; b.classList.toggle('on',state.ztf[k]); drawOverlay(); };
});
document.querySelector('[data-fib]').onclick = e => {
  state.fib = !state.fib; e.target.classList.toggle('on', state.fib); drawLevels();
};
document.querySelector('[data-ote]').onclick = e => {
  state.ote = !state.ote; e.target.classList.toggle('on', state.ote); drawOverlay();
};
document.querySelector('[data-sess]').onclick = e => {
  state.sess = !state.sess; e.target.classList.toggle('on', state.sess); drawLevels();
};

function renderFib(){
  const T = DATA[state.sym].tools || {}, box = el('fibBox');
  if (!T.fib){ box.innerHTML = ''; return; }
  const d = DATA[state.sym];
  box.innerHTML = '<div class="card"><div class="card-top"><b>Fib ' + T.fib.tf +
    '</b><small>импульс ' + (T.fib.dir === 'up' ? 'вверх' : 'вниз') + '</small></div>' +
    ['0.618','0.705','0.786','-0.18','-0.27'].map(k =>
      '<div class="rowline"><i>' + k + '</i><span>' + fmt(T.fib.levels[k], d.precision) + '</span></div>'
    ).join('') + '</div>';
}

chart.timeScale().subscribeVisibleLogicalRangeChange(() => paintLabels());

function fit(){
  chart.applyOptions({width: el('chart').clientWidth, height: el('chart').clientHeight});
  paintLabels();
}
new ResizeObserver(fit).observe(el('chartWrap'));

const _bs = buildSeries;
buildSeries = function(){ _bs(); renderFib(); setTimeout(paintLabels, 40); };

el('upBtn').onclick   = () => nudge(-paneH() * 0.12);
el('downBtn').onclick = () => nudge( paneH() * 0.12);
el('autoBtn').onclick = () => resetView();
bindVerticalPan();

renderHeader(); renderCards(); buildSeries(); fit();
</script>
</body>
</html>
"""


def build_html(payload: dict, lib: str, rows: int, va_pct: float, stamp: str, def_tf: str) -> str:
    html = HTML_TEMPLATE
    html = html.replace("__LIB__", lib)
    html = html.replace("__DATA__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    html = html.replace("__COLORS__", json.dumps(COLORS))
    html = html.replace("__FAMILIES__", json.dumps(FAMILIES))
    html = html.replace("__TITLES__", json.dumps(FAMILY_TITLE, ensure_ascii=False))
    html = html.replace("__TFLIST__", json.dumps([[lbl, str(m)] for lbl, m in CHART_TFS]))
    html = html.replace("__DEFTF__", def_tf)
    html = html.replace("__STAMP__", json.dumps(stamp, ensure_ascii=False))
    html = html.replace("__VA__", f"{va_pct:g}")
    html = html.replace("__ROWS__", str(rows))
    return html


# ════════════════════════════════════════════════════════════════════════
#  main
# ════════════════════════════════════════════════════════════════════════
def span_label(t0: int, t1: int) -> str:
    a = dt.datetime.fromtimestamp(t0 / 1000, UTC)
    b = dt.datetime.fromtimestamp((t1 - 1) / 1000, UTC)
    if a.date() == b.date():
        return f"{a:%d.%m}"
    return f"{a:%d.%m}–{b:%d.%m}"


def main() -> int:
    ap = argparse.ArgumentParser(description="DAL — расчёт уровней и HTML-график")
    ap.add_argument("--symbols", nargs="+", default=DEFAULT_SYMBOLS, help="тикеры Bybit linear")
    ap.add_argument("--days", type=int, default=31, help="глубина минуток (нужно ≥29)")
    ap.add_argument("--rows", type=int, default=150, help="корзин в профиле")
    ap.add_argument("--va", type=float, default=72.0, help="Value Area, %%")
    ap.add_argument("--edge", action="store_true", help="границы VAH/VAL по краю корзины, а не по центру")
    ap.add_argument("--out", default="dal_levels.html", help="выходной HTML")
    ap.add_argument("--cache", default="dal_cache", help="папка кэша")
    ap.add_argument("--print", dest="only_print", action="store_true", help="только вывести числа")
    ap.add_argument("--refresh-lib", action="store_true", help="перекачать Lightweight Charts")
    args = ap.parse_args()

    if args.days < 29:
        print(f"! --days {args.days}: для недельных уровней нужно минимум 29 дней", file=sys.stderr)

    now_ms = int(time.time() * 1000)
    centre = not args.edge
    payload: dict[str, dict] = {}

    print(f"Расчёт на {dt.datetime.fromtimestamp(now_ms/1000, UTC):%d.%m.%Y %H:%M} UTC")
    for sym in args.symbols:
        print(f"\n{sym}")
        k = load_klines(sym, args.days, args.cache)
        if len(k) < 1000:
            print(f"  ! мало данных ({len(k)}), пропускаю")
            continue

        tick = fetch_tick_size(sym)
        prec = max(0, len(f"{tick:.10f}".rstrip("0").split(".")[1])) if tick < 1 else 0
        levels = compute_levels(k, now_ms, args.rows, args.va, centre)

        for f in FAMILIES:
            lv = levels[f]
            lv["span"] = span_label(lv["from"], lv["to"])
            if args.only_print or True:
                mark = "" if lv["complete"] else "   ← мало данных"
                if lv["complete"]:
                    print(f"  {f:6s} {lv['span']:>12s}  VAH {lv['VAH']:>12,.{prec}f}"
                          f"  POC {lv['POC']:>12,.{prec}f}  VAL {lv['VAL']:>12,.{prec}f}")
                else:
                    print(f"  {f:6s} {lv['span']:>12s}{mark}")

        if args.only_print:
            continue

        daily = fetch_daily(sym, TF_BARS[1440])
        candles = {str(m): resample(k, m, TF_BARS[m]) for _, m in CHART_TFS if m not in (1440, 10080)}
        candles["1440"] = daily if daily else resample(k, 1440, TF_BARS[1440])
        weekly = fetch_klines(sym, "W", 400)
        candles["10080"] = [{"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]), "low": float(r[3]),
                             "close": float(r[4]), "volume": float(r[5])} for r in weekly[-TF_BARS[10080]:]] if weekly is not None else []
        tools = {}
        if build_tools is not None:
            try:
                tools = build_tools(k, now_ms, daily, w_long=weekly)
                nz = len(tools.get("zones", []))
                print(f"  разметка: {nz} зон (OB+FVG), фибо "
                      f"{'есть' if tools.get('fib_main') else 'нет'}, "
                      f"{len(tools.get('sessions', {}))} сессионных уровней")
            except Exception as exc:                    # noqa: BLE001
                print(f"  ! разметка не построена: {exc}")
        payload[sym] = {
            "tools": tools,
            "label": sym.replace("USDT", "") + "USDT.P",
            "precision": prec,
            "minMove": tick,
            "levels": {f: {kk: levels[f][kk] for kk in
                           ("VAH", "POC", "VAL", "complete", "span", "bars")} for f in FAMILIES},
            "candles": candles,
        }

    if args.only_print:
        return 0
    if not payload:
        print("Нечего выводить.", file=sys.stderr)
        return 1

    lib = get_lib(args.cache, args.refresh_lib)
    stamp = dt.datetime.fromtimestamp(now_ms / 1000, UTC).strftime("%d.%m.%Y %H:%M UTC")
    html = build_html(payload, lib, args.rows, args.va, stamp, "5")

    out = os.path.abspath(args.out)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nHTML: {out}  ({len(html)/1048576:.1f} МБ, открывается без интернета)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
