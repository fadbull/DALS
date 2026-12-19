"""Data access and level calculations for the DAL command-line tool."""

from __future__ import annotations

import datetime as dt
import gzip
import json
import os
import time
import urllib.error
import urllib.request

import numpy as np

UTC = dt.timezone.utc

API = "https://api.bybit.com/v5"

LIB_URL = "https://unpkg.com/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"

DAY_MS = 86_400_000

WEEK_MS = 7 * DAY_MS

DEFAULT_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "XAUUSDT"]

CHART_TFS = [("1m", 1), ("3m", 3), ("5m", 5), ("15m", 15), ("1h", 60), ("4h", 240), ("1D", 1440), ("1W", 10080)]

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


def _kline_rows(url: str, strict: bool) -> list:
    response = http_json(url, retries=1, timeout=5) if strict else http_json(url)
    if strict:
        if response.get("retCode") != 0:
            raise RuntimeError(f"Bybit retCode={response.get('retCode')}: {response.get('retMsg', '')}")
        result = response.get("result")
        if not isinstance(result, dict) or not isinstance(result.get("list"), list):
            raise ValueError("Bybit: неверный ответ истории свечей")
    return response.get("result", {}).get("list", [])


def fetch_daily(symbol: str, bars: int = 400, *, strict: bool = False) -> list[dict]:
    """Дневные свечи прямо с биржи: в 1m-кэше истории на 1D не хватает."""
    now = int(time.time() * 1000)
    url = (f"{API}/market/kline?category=linear&symbol={symbol}"
           f"&interval=D&end={now}&limit={min(bars, 1000)}")
    try:
        rows = _kline_rows(url, strict)
    except Exception:                                   # noqa: BLE001
        if strict:
            raise
        return []
    rows = sorted(rows, key=lambda r: int(r[0]))
    return [{"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]),
             "low": float(r[3]), "close": float(r[4])} for r in rows]


def fetch_klines(symbol: str, interval: str = "240", bars: int = 1000, *,
                 strict: bool = False) -> np.ndarray:
    """Свечи ТФ прямо с биржи (для 4h-зон интереса нужно ~полгода истории)."""
    now = int(time.time() * 1000)
    url = (f"{API}/market/kline?category=linear&symbol={symbol}"
           f"&interval={interval}&end={now}&limit={min(bars, 1000)}")
    try:
        rows = _kline_rows(url, strict)
    except Exception:                                   # noqa: BLE001
        if strict:
            raise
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
