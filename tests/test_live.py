#!/usr/bin/env python3
"""
Тесты живых данных (dal_live.py) без сети: сборка свечей, свой WebSocket-
сервер на localhost, обрывы, переключение режимов, прокси, докачка.

    python3 tests/test_live.py
"""
import base64
import hashlib
import json
import os
import socket
import struct
import sys
import threading
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dal_live import LiveFeed, MinuteBook, last_tf_bar, WSClient  # noqa: E402
from dal_levels import resample  # noqa: E402

T0 = 1_795_000_000_000 // 60_000 * 60_000


# ═════════════════════ поддельный WebSocket-сервер Bybit ═════════════════════
class FakeBybit:
    """Принимает подписку, шлёт сделки и kline, умеет рвать соединение."""

    def __init__(self):
        self.srv = socket.socket()
        self.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(5)
        self.port = self.srv.getsockname()[1]
        self.subs = []
        self.conns = []
        self.accepting = True
        self.pings = 0
        threading.Thread(target=self._accept, daemon=True).start()

    @property
    def url(self):
        return f"ws://127.0.0.1:{self.port}/v5/public/linear"

    def _accept(self):
        while True:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            if not self.accepting:
                c.close()
                continue
            threading.Thread(target=self._serve, args=(c,), daemon=True).start()

    def _serve(self, c):
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += c.recv(1024)
        key = [l.split(b": ")[1] for l in buf.split(b"\r\n") if l.lower().startswith(b"sec-websocket-key")][0]
        acc = base64.b64encode(hashlib.sha1(key + b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest())
        c.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                  b"Sec-WebSocket-Accept: " + acc + b"\r\n\r\n")
        self.conns.append(c)
        try:
            while True:
                h = c.recv(2)
                if len(h) < 2:
                    break
                n = h[1] & 0x7F
                if n == 126:
                    n = struct.unpack("!H", c.recv(2))[0]
                mask = c.recv(4)
                data = b""
                while len(data) < n:
                    data += c.recv(n - len(data))
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
                op = h[0] & 0x0F
                if op == 8:
                    break
                if op == 1:
                    msg = json.loads(data)
                    if msg.get("op") == "subscribe":
                        self.subs += msg["args"]
                    if msg.get("op") == "ping":
                        self.pings += 1
                        self.send(c, json.dumps({"op": "pong"}))
        except OSError:
            pass

    @staticmethod
    def frame(text, op=1):
        d = text.encode() if isinstance(text, str) else text
        n = len(d)
        h = bytes([0x80 | op]) + (bytes([n]) if n < 126 else bytes([126]) + struct.pack("!H", n))
        return h + d

    def send(self, c, text, op=1):
        try:
            c.sendall(self.frame(text, op))
        except OSError:
            pass

    def broadcast(self, obj):
        for c in list(self.conns):
            self.send(c, json.dumps(obj))

    def trade(self, sym, ts, p, v, eid="x"):
        self.broadcast({"topic": f"publicTrade.{sym}", "type": "snapshot", "ts": ts,
                        "data": [{"T": ts, "s": sym, "S": "Buy", "v": str(v), "p": str(p), "i": eid}]})

    def kill_all(self):
        for c in list(self.conns):
            try:
                c.shutdown(socket.SHUT_RDWR)
                c.close()
            except OSError:
                pass
        self.conns.clear()

    def close(self):
        self.accepting = False
        self.kill_all()
        self.srv.close()


def make_feed(urls, bars=None, recent=None, **kw):
    lock = threading.Lock()
    bars = bars if bars is not None else {"BTCUSDT": np.array([[T0, 100, 100, 100, 100, 1.0]])}
    book = MinuteBook(bars, lock)
    calls = {"fetch": [], "http": 0}

    def fetch_1m(sym, a, b, verbose=False):
        calls["fetch"].append((sym, a, b))
        return np.empty((0, 6))

    def http_json(url):
        calls["http"] += 1
        if recent is None:
            raise ConnectionError("REST недоступен")
        return {"result": {"list": recent()}}

    kw.setdefault("confirm_period", 3600)
    feed = LiveFeed(["BTCUSDT"], book, fetch_1m, http_json, "http://api", ws_urls=urls,
                    log=lambda *a: None, **kw)
    return feed, book, calls


def wait(cond, timeout=8.0):
    t = time.time() + timeout
    while time.time() < t:
        if cond():
            return True
        time.sleep(0.05)
    return False


# ════════════════════════════════ тесты ════════════════════════════════
def test_minutebook_trades_and_confirm():
    lock = threading.Lock()
    bars = {"X": np.array([[T0, 10, 10, 10, 10, 1.0]])}
    b = MinuteBook(bars, lock)
    b.trade("X", T0 + 1000, 12, 2)
    b.trade("X", T0 + 2000, 9, 1)
    b.trade("X", T0 + 3000, 11, 1)
    assert bars["X"][-1].tolist() == [T0, 10, 12, 9, 11, 5], bars["X"]
    b.trade("X", T0 + 60_500, 13, 1)                       # новая минута
    assert len(bars["X"]) == 2 and bars["X"][-1].tolist() == [T0 + 60_000, 11, 13, 11, 13, 1], bars["X"]  # open = close прошлой
    b.trade("X", T0 - 60_000, 1, 1)                        # старая сделка — игнор
    assert len(bars["X"]) == 2
    b.confirm("X", np.array([[T0, 10, 12.5, 8.8, 11, 6.0]]))   # официальная минутка
    assert bars["X"][0].tolist() == [T0, 10, 12.5, 8.8, 11, 6.0] and len(bars["X"]) == 2, bars["X"]


def test_last_tf_bar_matches_resample():
    rng = np.random.default_rng(0)
    n = 3000
    ts = T0 + np.arange(n) * 60_000
    c = 100 + np.cumsum(rng.normal(0, .1, n))
    k = np.column_stack([ts, c, c + .2, c - .2, c + .05, rng.random(n)])
    for m in (5, 15, 60, 240, 1440):
        full = resample(k, m, 10)[-1]
        got = last_tf_bar(k, m)
        for key in ("time", "open", "high", "low", "close"):
            assert abs(full[key] - got[key]) < 1e-9, (m, key, full, got)
        assert abs(full["volume"] - got["volume"]) < 1e-6


def test_ws_subscribe_trades_kline_and_ping():
    fb = FakeBybit()
    feed, book, calls = make_feed([fb.url], ping=0.3)
    threading.Thread(target=feed.run, daemon=True).start()
    assert wait(lambda: feed.mode == "ws" and "publicTrade.BTCUSDT" in fb.subs), (feed.mode, fb.subs)
    assert "kline.1.BTCUSDT" in fb.subs
    assert calls["fetch"], "после подключения не докачали минутки"
    fb.trade("BTCUSDT", T0 + 5000, 105, 2)
    assert wait(lambda: book.bars["BTCUSDT"][-1][2] == 105), book.bars
    fb.broadcast({"topic": "kline.1.BTCUSDT", "data": [{"start": T0, "open": "100", "high": "106",
                  "low": "99", "close": "104", "volume": "7", "confirm": True}]})
    assert wait(lambda: book.bars["BTCUSDT"][0].tolist() == [T0, 100, 106, 99, 104, 7]), book.bars
    assert wait(lambda: fb.pings > 0), "клиент не шлёт ping"
    feed.stop.set()
    fb.close()


def test_ws_reconnect_after_drop():
    fb = FakeBybit()
    feed, book, calls = make_feed([fb.url])
    threading.Thread(target=feed.run, daemon=True).start()
    assert wait(lambda: feed.mode == "ws" and fb.conns)
    fb.trade("BTCUSDT", T0 + 1000, 101, 1)
    assert wait(lambda: feed.last_msg > 0)
    n0 = len(calls["fetch"])
    fb.kill_all()                                          # обрыв
    assert wait(lambda: feed.reconnects >= 1 and fb.conns, 10), "не переподключился"
    assert wait(lambda: len(calls["fetch"]) > n0), "после обрыва не докачали пропуск"
    feed.stop.set()
    fb.close()


def test_stale_connection_is_dropped():
    fb = FakeBybit()
    feed, book, calls = make_feed([fb.url], stale=1.0, ping=100)
    threading.Thread(target=feed.run, daemon=True).start()
    assert wait(lambda: feed.mode == "ws")
    fb.trade("BTCUSDT", T0 + 1000, 101, 1)                 # одно сообщение и тишина
    assert wait(lambda: feed.reconnects >= 1, 8), "молчащее соединение не сброшено"
    feed.stop.set()
    fb.close()


def test_fallback_to_alt_domain():
    dead = socket.socket(); dead.bind(("127.0.0.1", 0)); port = dead.getsockname()[1]; dead.close()
    fb = FakeBybit()
    feed, book, calls = make_feed([f"ws://127.0.0.1:{port}/x", fb.url])
    threading.Thread(target=feed.run, daemon=True).start()
    assert wait(lambda: feed.mode == "ws-alt"), feed.mode
    feed.stop.set()
    fb.close()


def test_ws_blocked_rest_dedupe_and_return_to_ws():
    dead = socket.socket(); dead.bind(("127.0.0.1", 0)); port = dead.getsockname()[1]; dead.close()
    trades = [{"execId": "a", "time": T0 + 1000, "price": "101", "size": "1"},
              {"execId": "b", "time": T0 + 2000, "price": "103", "size": "2"}]
    feed, book, calls = make_feed([f"ws://127.0.0.1:{port}/x"], recent=lambda: list(trades),
                                  rest_period=0.1, ws_retry=1.0)
    threading.Thread(target=feed.run, daemon=True).start()
    assert wait(lambda: feed.mode == "rest"), feed.mode
    assert wait(lambda: calls["http"] >= 3)
    row = book.bars["BTCUSDT"][-1]
    assert row[2] == 103 and row[5] == 1 + 1 + 2, f"дубли сделок не отброшены: {row}"
    # WebSocket «разблокировали» — через ws_retry сервер вернётся на него
    fb = FakeBybit()
    feed.ws_urls = [fb.url]
    assert wait(lambda: feed.mode == "ws", 6), feed.mode
    feed.stop.set()
    fb.close()


def test_rest_down_goes_to_poll_and_back():
    dead = socket.socket(); dead.bind(("127.0.0.1", 0)); port = dead.getsockname()[1]; dead.close()
    state = {"ok": False}

    def recent():
        if not state["ok"]:
            raise ConnectionError("down")
        return []
    feed, book, calls = make_feed([f"ws://127.0.0.1:{port}/x"], recent=recent,
                                  rest_period=0.05, poll_period=0.2, ws_retry=60, use_ws=False)
    threading.Thread(target=feed.run, daemon=True).start()
    assert wait(lambda: feed.mode == "poll"), feed.mode
    state["ok"] = True
    assert wait(lambda: feed.mode == "rest"), feed.mode
    feed.stop.set()


def test_proxy_connect():
    fb = FakeBybit()
    px = socket.socket(); px.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    px.bind(("127.0.0.1", 0)); px.listen(2)
    used = {"n": 0}

    def proxy():
        c, _ = px.accept()
        req = b""
        while b"\r\n\r\n" not in req:
            req += c.recv(1024)
        used["n"] += 1
        host, port = req.split(b" ")[1].decode().split(":")
        up = socket.create_connection((host, int(port)))
        c.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")

        def pipe(a, b):
            try:
                while True:
                    d = a.recv(4096)
                    if not d:
                        break
                    b.sendall(d)
            except OSError:
                pass
        threading.Thread(target=pipe, args=(c, up), daemon=True).start()
        threading.Thread(target=pipe, args=(up, c), daemon=True).start()
    threading.Thread(target=proxy, daemon=True).start()
    ws = WSClient(fb.url, proxy=f"http://127.0.0.1:{px.getsockname()[1]}")
    ws.connect()
    ws.send(json.dumps({"op": "subscribe", "args": ["publicTrade.ETHUSDT"]}))
    assert wait(lambda: "publicTrade.ETHUSDT" in fb.subs), "подписка через прокси не дошла"
    assert used["n"] == 1
    ws.close(); fb.close(); px.close()


def test_confirm_rest_heals_hole_after_sleep():
    """Сон/обрыв: первая сделка после паузы — «сейчас», между ней и прошлой минутой
    дыра. Сверка с REST должна докачать дыру, а не только последние минуты."""
    now = int(time.time() * 1000) // 60_000 * 60_000
    start = now - 300 * 60_000
    bars = {"BTCUSDT": np.array([[start + i * 60_000, 100, 100, 100, 100, 1.0] for i in range(5)])}
    feed, book, calls = make_feed([], bars=bars)

    def fetch_1m(sym, a, b, verbose=False):
        calls["fetch"].append((sym, a, b))
        t0 = -(-a // 60_000) * 60_000
        return np.array([[t, 101, 101, 101, 101, 1.0] for t in range(t0, min(b, now) + 1, 60_000)], float)
    feed.fetch_1m = fetch_1m
    book.trade("BTCUSDT", now + 500, 105, 1)                   # первая сделка после паузы
    feed.confirm_rest()
    t = book.bars["BTCUSDT"][:, 0]
    assert (np.diff(t) == 60_000).all(), f"дыра осталась: {len(t)} минут, шаги {set(np.diff(t).tolist())}"
    assert "BTCUSDT" in book.healed, "сервер не узнал, что история изменилась"


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            t = time.time()
            try:
                fn(); print(f"ok   {name}  ({time.time() - t:.1f} с)")
            except Exception as e:                       # noqa: BLE001
                fails += 1; print("FAIL", name, type(e).__name__, e)
    sys.exit(1 if fails else 0)
