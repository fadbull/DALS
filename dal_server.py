#!/usr/bin/env python3
"""
dal_server.py — локальный сервер данных для дашборда DAL.

Разделение ответственности:
    • Сервер считает уровни и отдаёт JSON. Ничего не рисует.
    • Дашборд (папка dashboard/) — обычные статические файлы.
      Правьте index.html и app.js когда угодно, сервер их не трогает:
      достаточно обновить вкладку, перезапуск не нужен.

Что как часто обновляется:
    свечи      — в реальном времени: сделки Bybit по WebSocket (dal_live.py),
                 при блокировке — быстрый REST раз в ~1 с, в крайнем случае
                 опрос раз в 15 с; в браузер — потоком SSE /api/stream
    разметка   — каждые 5 мин (уровни DAL, OB, FVG, фибо, PDH/PDL)

Запуск:
    python3 dal_server.py
    открыть http://127.0.0.1:8787

    python3 dal_server.py --port 9000 --symbols BTCUSDT ETHUSDT
    python3 dal_server.py --tick 30 --markup 600
    python3 dal_server.py --no-ws               # без WebSocket, сразу REST
    python3 dal_server.py --proxy http://127.0.0.1:3128   # прокси для WS (REST берёт HTTPS_PROXY)

Остановка — Ctrl+C.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import threading
import time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dal_levels import (                                   # noqa: E402
    API, CHART_TFS, DEFAULT_SYMBOLS, FAMILIES, TF_BARS, UTC,
    compute_levels, fetch_1m, fetch_daily, fetch_tick_size, fetch_klines,
    http_json, load_klines, resample, span_label,
)

from dal_live import LiveFeed, MinuteBook, last_tf_bar, WS_URLS   # noqa: E402

try:
    from dal_tools import build_tools                      # noqa: E402
except ImportError:
    build_tools = None

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "dashboard")

LOCK = threading.Lock()
STATE: dict = {
    "symbols": {},
    "markupRev": 0,
    "ts": 0,
    "config": {},
}
BARS: dict[str, np.ndarray] = {}
META: dict[str, dict] = {}
FEED: LiveFeed | None = None
BOOK: MinuteBook | None = None
STREAM = {"seq": 0, "payload": None}
STREAM_CV = threading.Condition()


def log(msg: str) -> None:
    print(f"{dt.datetime.now():%H:%M:%S}  {msg}", flush=True)


DAILY_MIN = 1440
WEEKLY_MIN = 10080


def rebuild_candles(sym: str) -> dict:
    k = BARS[sym]
    out = {str(m): resample(k, m, TF_BARS[m]) for _, m in CHART_TFS if m not in (DAILY_MIN, WEEKLY_MIN)}
    out[str(DAILY_MIN)] = STATE["symbols"].get(sym, {}).get("candles", {}).get(str(DAILY_MIN)) or []
    out[str(WEEKLY_MIN)] = STATE["symbols"].get(sym, {}).get("candles", {}).get(str(WEEKLY_MIN)) or []
    return out


def refresh_candles(symbols: list[str]) -> None:
    now = int(time.time() * 1000)
    for sym in symbols:
        k = BARS.get(sym)
        if k is None or not len(k):
            continue
        since = int(k[-1, 0])
        try:
            fresh = fetch_1m(sym, since, now, verbose=False)
        except Exception as exc:                            # noqa: BLE001
            log(f"[{sym}] свечи не обновились: {exc}")
            continue
        if len(fresh):
            merged = np.vstack([k[k[:, 0] < fresh[0, 0]], fresh])
            BARS[sym] = merged
        with LOCK:
            if sym in STATE["symbols"]:
                STATE["symbols"][sym]["candles"] = rebuild_candles(sym)
    with LOCK:
        STATE["ts"] = int(time.time())


def refresh_markup(symbols: list[str], args) -> None:
    now = int(time.time() * 1000)
    for sym in symbols:
        with LOCK:
            k = BARS.get(sym)
            k = None if k is None else k.copy()
        if k is None or len(k) < 1000:
            continue
        levels = compute_levels(k, now, args.rows, args.va, True)
        for f in FAMILIES:
            levels[f]["span"] = span_label(levels[f]["from"], levels[f]["to"])
        daily = fetch_daily(sym, TF_BARS[1440])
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
            if len(weekly_raw):
                candles["10080"] = [{"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]), "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])} for r in weekly_raw[-TF_BARS[WEEKLY_MIN]:]]
            STATE["symbols"][sym] = {
                "label": sym.replace("USDT", "") + "USDT.P",
                "precision": meta["precision"],
                "minMove": meta["tick"],
                "levels": {f: {kk: levels[f][kk] for kk in
                               ("VAH", "POC", "VAL", "complete", "span", "bars")}
                           for f in FAMILIES},
                "tools": tools,
                "candles": candles,
            }
    with LOCK:
        STATE["markupRev"] += 1
        STATE["ts"] = int(time.time())
    log(f"разметка пересчитана (rev {STATE['markupRev']})")


def live_status() -> dict:
    return FEED.status() if FEED else {"mode": "poll", "age": None}


def tick_payload() -> dict:
    with LOCK:
        last = {}
        for sym, d in STATE["symbols"].items():
            per = {}
            for tf, arr in (d.get("candles") or {}).items():
                if arr:
                    per[tf] = arr[-3:]
            last[sym] = per
        return {"ts": STATE["ts"], "markupRev": STATE["markupRev"], "last": last, "live": live_status()}


def _tf_tail(k: np.ndarray, minutes: int) -> list[dict]:
    """Две последние свечи ТФ из минуток: сверка минутки могла задеть и прошлую."""
    out = []
    b = last_tf_bar(k, minutes)
    if b is None:
        return out
    i = int(np.searchsorted(k[:, 0], b["time"] * 1000, "left"))
    if i > 0:
        p = last_tf_bar(k[:i], minutes)
        if p:
            out.append(p)
    out.append(b)
    return out


def emit_once(force: bool = False) -> bool:
    if BOOK is None:
        return False
    with LOCK:
        dirty = set(BOOK.dirty)
        BOOK.dirty.clear()
        healed = set(BOOK.healed)
        BOOK.healed.clear()
        last = {}
        # сверка докачала старую дыру — пересобрать свечи целиком, клиент возьмёт полный снимок
        if healed:
            for sym in healed:
                if sym in STATE["symbols"] and sym in BARS:
                    STATE["symbols"][sym]["candles"] = rebuild_candles(sym)
            STATE["markupRev"] += 1
        for sym in dirty:
            k = BARS.get(sym)
            d = STATE["symbols"].get(sym)
            if k is None or not len(k) or d is None:
                continue
            per = {}
            for _, m in CHART_TFS:
                key = str(m)
                arr = d["candles"].setdefault(key, [])
                for bar in _tf_tail(k, m):
                    if arr and arr[-1]["time"] == bar["time"]:
                        arr[-1] = bar
                    elif len(arr) > 1 and arr[-2]["time"] == bar["time"]:
                        arr[-2] = bar
                    elif not arr or bar["time"] > arr[-1]["time"]:
                        arr.append(bar)
                        if len(arr) > TF_BARS[m] + 50:
                            del arr[:len(arr) - TF_BARS[m]]
                per[key] = arr[-2:]
            last[sym] = per
        if dirty or healed:
            STATE["ts"] = int(time.time())
        payload = {"ts": STATE["ts"], "markupRev": STATE["markupRev"], "last": last, "live": live_status()}
    if not last and not force:
        return False
    with STREAM_CV:
        STREAM["seq"] += 1
        STREAM["payload"] = payload
        STREAM_CV.notify_all()
    return True


def emitter(period: float):
    last_beat = 0.0
    while True:
        time.sleep(period)
        try:
            beat = time.time() - last_beat >= 1.0
            emit_once(force=beat)
            if beat:
                last_beat = time.time()
        except Exception as exc:                            # noqa: BLE001
            log(f"[поток] ошибка: {exc}")


class QuietServer(ThreadingHTTPServer):
    """Браузер сам рвёт соединения (обновление страницы, таймаут, закрытие SSE) —
    это штатно, поэтому не печатаем трейсбэк для ConnectionError/BrokenPipe."""
    daemon_threads = True

    def handle_error(self, request, client_address):
        import sys
        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            return
        super().handle_error(request, client_address)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=WEB, **kw)

    def log_message(self, fmt, *a):
        pass

    def _json(self, obj):
        body = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):                                       # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == "/api/snapshot":
            with LOCK:
                self._json({"ts": STATE["ts"], "markupRev": STATE["markupRev"],
                            "config": STATE["config"], "symbols": STATE["symbols"]})
            return
        if path == "/api/tick":
            self._json(tick_payload())
            return
        if path == "/api/stream":
            self._stream()
            return
        if path == "/api/status":
            with LOCK:
                self._json({"ts": STATE["ts"], "markupRev": STATE["markupRev"],
                            "symbols": list(STATE["symbols"]), "live": live_status()})
            return
        if path == "/":
            self.path = "/index.html"
        self._no_cache = True
        return super().do_GET()

    def _stream(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        seq = -1
        try:
            self.wfile.write(b"retry: 2000\n\n")
            first = tick_payload()
            self.wfile.write(("data: " + json.dumps(first, separators=(",", ":")) + "\n\n").encode())
            self.wfile.flush()
            while True:
                with STREAM_CV:
                    STREAM_CV.wait_for(lambda: STREAM["seq"] != seq, timeout=15)
                    if STREAM["seq"] == seq:
                        payload = None
                    else:
                        seq, payload = STREAM["seq"], STREAM["payload"]
                if payload is None:
                    self.wfile.write(b": keepalive\n\n")
                else:
                    self.wfile.write(("data: " + json.dumps(payload, separators=(",", ":")) + "\n\n").encode())
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def end_headers(self):
        if getattr(self, "_no_cache", False):
            self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()


def loop(fn, period: float, name: str, first_delay: float = 0.0):
    if first_delay:
        time.sleep(first_delay)
    while True:
        try:
            fn()
        except Exception as exc:                            # noqa: BLE001
            log(f"[{name}] ошибка: {exc}")
        time.sleep(period)


def main() -> int:
    ap = argparse.ArgumentParser(description="Локальный сервер данных для дашборда DAL")
    ap.add_argument("--symbols", nargs="+", default=DEFAULT_SYMBOLS)
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--host", default="127.0.0.1", help="127.0.0.1 — только этот компьютер")
    ap.add_argument("--days", type=int, default=45,
                    help="дней минуток: 45 — чтобы PoC swing дневного импульса считался по 1m")
    ap.add_argument("--rows", type=int, default=150)
    ap.add_argument("--va", type=float, default=72.0)
    ap.add_argument("--cache", default=os.path.join(HERE, "dal_cache"))
    ap.add_argument("--tick", type=float, default=15, help="период обновления свечей, с")
    ap.add_argument("--markup", type=float, default=300, help="период пересчёта разметки, с")
    ap.add_argument("--no-ws", action="store_true", help="не пробовать WebSocket, сразу быстрый REST")
    ap.add_argument("--ws-url", nargs="+", default=WS_URLS, help="адреса WebSocket по порядку")
    ap.add_argument("--proxy", default=None, help="HTTP-прокси для WebSocket (иначе HTTPS_PROXY)")
    ap.add_argument("--emit", type=float, default=0.2, help="как часто слать обновления в браузер, с")
    args = ap.parse_args()

    if not os.path.isdir(WEB):
        print(f"Нет папки дашборда: {WEB}", file=sys.stderr)
        return 1

    STATE["config"] = {"rows": args.rows, "va": args.va,
                       "tick": args.tick, "markup": args.markup}

    log(f"загружаю историю по {len(args.symbols)} инструментам…")
    for sym in args.symbols:
        BARS[sym] = load_klines(sym, args.days, args.cache, verbose=False)
        tick = fetch_tick_size(sym)
        prec = max(0, len(f"{tick:.10f}".rstrip('0').split('.')[1])) if tick < 1 else 0
        META[sym] = {"tick": tick, "precision": prec}
        log(f"  {sym}: {len(BARS[sym]):,} минуток")

    refresh_markup(args.symbols, args)

    global FEED, BOOK
    BOOK = MinuteBook(BARS, LOCK)
    FEED = LiveFeed(args.symbols, BOOK, fetch_1m, http_json, API, ws_urls=args.ws_url,
                    proxy=args.proxy, use_ws=not args.no_ws, log=log, poll_period=args.tick)
    threading.Thread(target=FEED.run, daemon=True, name="live").start()
    threading.Thread(target=FEED.confirm_loop, daemon=True, name="confirm").start()
    threading.Thread(target=emitter, args=(args.emit,), daemon=True, name="emit").start()
    threading.Thread(target=loop, args=(lambda: refresh_markup(args.symbols, args),
                                        args.markup, "разметка", args.markup), daemon=True).start()

    srv = QuietServer((args.host, args.port), Handler)
    srv.daemon_threads = True
    log(f"дашборд: http://{args.host}:{args.port}")
    log(f"свечи в реальном времени (WS → REST 1 с → опрос {args.tick:g} с), "
        f"разметка каждые {args.markup:g} с. Ctrl+C — стоп.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        log("остановлен")
    return 0


if __name__ == "__main__":
    sys.exit(main())
