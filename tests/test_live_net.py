#!/usr/bin/env python3
"""
Проверка живых данных на НАСТОЯЩЕМ Bybit (нужна сеть, ~2 минуты):

  1. WebSocket основной домен: минутка, собранная из сделок, совпадает с
     официальной минуткой REST (OHLC точно, объём ±0.5 %); задержка сделок.
  2. Запасной домен stream.bytick.com: подключение и поток сделок.
  3. Быстрый REST (recent-trade): минутка из сделок против REST-минутки.

    python3 tests/test_live_net.py
Код выхода 2 — нет сети (проверка пропущена, это не провал).
"""
import os
import sys
import threading
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dal_live import LiveFeed, MinuteBook, WS_URLS  # noqa: E402
from dal_levels import fetch_1m, http_json, API  # noqa: E402

SYM = "BTCUSDT"


OFFSET = 0.0          # часы Bybit − локальные, мс (задержку меряем по часам биржи)


class RawBook(MinuteBook):
    """Минутки ТОЛЬКО из сделок: сверка с REST отключена, чтобы проверить сборку."""
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.lat = []
        self.t_start = time.time() * 1000 + OFFSET + 3000

    def confirm(self, sym, rows):
        pass

    def trade(self, sym, ts_ms, price, size):
        # задержку меряем только по сделкам после старта (REST сначала отдаёт историю)
        if ts_ms > self.t_start:
            self.lat.append(time.time() * 1000 + OFFSET - ts_ms)
        super().trade(sym, ts_ms, price, size)


def run_mode(urls, use_ws, seconds_after_minute=8):
    now = int(time.time() * 1000)
    m0 = now // 60_000 * 60_000
    bars = {SYM: np.array([[m0 - 60_000, 0, 0, 0, 0, 0.0]])}
    book = RawBook(bars, threading.Lock())
    feed = LiveFeed([SYM], book, lambda *a, **k: np.empty((0, 6)), http_json, API,
                    ws_urls=urls, use_ws=use_ws, log=lambda *a: None, rest_period=0.5,
                    confirm_period=3600, ws_retry=3600)
    th = threading.Thread(target=feed.run, daemon=True)
    th.start()
    # первая ПОЛНАЯ минута — следующая после старта
    full = m0 + 60_000
    deadline = full + 60_000 + seconds_after_minute * 1000
    while time.time() * 1000 < deadline:
        time.sleep(0.5)
    feed.stop.set()
    k = bars[SYM]
    got = k[k[:, 0] == full]
    ref = fetch_1m(SYM, full, full + 60_000, verbose=False)
    ref = ref[ref[:, 0] == full]
    return feed, book, (got[0] if len(got) else None), (ref[0] if len(ref) else None)


def check(name, feed, book, got, ref, expect_mode):
    ok = True
    print(f"── {name}: режим {feed.mode}, сделок {len(book.lat)}, "
          f"задержка медиана {np.median(book.lat) if book.lat else float('nan'):.0f} мс")
    if feed.mode != expect_mode:
        print(f"   FAIL режим {feed.mode}, ожидался {expect_mode}"); ok = False
    if got is None or ref is None:
        print("   FAIL нет минутки для сверки", got, ref); return False
    for i, nm in ((1, "open"), (2, "high"), (3, "low"), (4, "close")):
        if abs(got[i] - ref[i]) > 1e-9:
            print(f"   FAIL {nm}: из сделок {got[i]} vs REST {ref[i]}"); ok = False
    dv = abs(got[5] - ref[5]) / max(ref[5], 1e-9)
    print(f"   OHLC из сделок {got[1:5].tolist()} | REST {ref[1:5].tolist()} | объём {got[5]:.3f} vs {ref[5]:.3f} ({dv*100:.2f} %)")
    if dv > 0.005:
        print("   FAIL объём расходится больше 0.5 %"); ok = False
    if ok:
        print("   ok")
    return ok


def main():
    global OFFSET
    try:
        t0 = time.time() * 1000
        r = http_json(f"{API}/market/time")
        t1 = time.time() * 1000
        OFFSET = int(r["result"]["timeNano"]) / 1e6 - (t0 + t1) / 2
    except Exception as e:                                 # noqa: BLE001
        print("нет сети до Bybit — проверка пропущена:", e)
        sys.exit(2)
    fails = 0
    f, b, g, r = run_mode([WS_URLS[0]], True)
    fails += not check("WebSocket stream.bybit.com", f, b, g, r, "ws")
    f, b, g, r = run_mode([WS_URLS[1]], True, seconds_after_minute=2)
    fails += not check("WebSocket stream.bytick.com (запасной)", f, b, g, r, "ws")
    f, b, g, r = run_mode(["ws://127.0.0.1:1/blocked"], True)
    fails += not check("WebSocket заблокирован → быстрый REST", f, b, g, r, "rest")
    print("\nИТОГ:", "всё зелёное" if not fails else f"провалов: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
