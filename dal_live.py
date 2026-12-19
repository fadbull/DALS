#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dal_live.py — живые данные Bybit для сервера дашборда.

Цепочка режимов (переключается сама, текущий режим виден в статусе дашборда):

    ws        WebSocket wss://stream.bybit.com/v5/public/linear
              publicTrade.* — каждая сделка (≈ реальное время),
              kline.1.*     — официальное закрытие минутки (confirm=true)
    ws-alt    то же через запасной домен Bybit stream.bytick.com
              (если провайдер режет основной домен по имени)
    rest      быстрый REST-опрос: /v5/market/recent-trade раз в ~1 с по каждому
              символу (сделки с дедупликацией по execId) — задержка ~1–2 с
    poll      старый режим: минутки по REST раз в 15 с

Сделки собираются в текущую 1m-свечу; закрытые минуты всегда сверяются с
официальными минутками REST (раз в минуту) и kline.confirm — расхождений
с историей нет. После обрыва пропущенные минуты докачиваются.

WebSocket-клиент написан на стандартной библиотеке (ssl + socket), внешних
зависимостей нет. Прокси: HTTP CONNECT из --proxy или HTTPS_PROXY/https_proxy.
"""

from __future__ import annotations

import base64
import json
import os
import random
import socket
import ssl
import struct
import threading
import time
import urllib.parse

import numpy as np

WS_URLS = ["wss://stream.bybit.com/v5/public/linear",
           "wss://stream.bytick.com/v5/public/linear"]


# ═════════════════════════ минимальный WebSocket-клиент ═════════════════════════
class WSClosed(Exception):
    pass


class WSClient:
    """RFC 6455, только то, что нужно: текст, ping/pong, close, фрагментация."""

    def __init__(self, url: str, timeout: float = 10.0, proxy: str | None = None):
        self.url = url
        self.timeout = timeout
        self.proxy = proxy
        self.sock = None
        self.lock = threading.Lock()

    def connect(self):
        u = urllib.parse.urlparse(self.url)
        secure = u.scheme == "wss"
        host, port = u.hostname, u.port or (443 if secure else 80)
        path = (u.path or "/") + (("?" + u.query) if u.query else "")
        if self.proxy:
            pu = urllib.parse.urlparse(self.proxy if "://" in self.proxy else "http://" + self.proxy)
            raw = socket.create_connection((pu.hostname, pu.port or 8080), timeout=self.timeout)
            req = f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n"
            if pu.username:
                cred = base64.b64encode(f"{pu.username}:{pu.password or ''}".encode()).decode()
                req += f"Proxy-Authorization: Basic {cred}\r\n"
            raw.sendall((req + "\r\n").encode())
            resp = self._read_headers(raw)
            if b" 200" not in resp.split(b"\r\n", 1)[0]:
                raise ConnectionError(f"прокси отказал: {resp[:80]!r}")
        else:
            raw = socket.create_connection((host, port), timeout=self.timeout)
        if secure:
            ctx = ssl.create_default_context()
            raw = ctx.wrap_socket(raw, server_hostname=host)
        key = base64.b64encode(os.urandom(16)).decode()
        raw.sendall((f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\n"
                     f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                     f"Sec-WebSocket-Version: 13\r\n\r\n").encode())
        resp = self._read_headers(raw)
        if b" 101" not in resp.split(b"\r\n", 1)[0]:
            raise ConnectionError(f"нет апгрейда до WebSocket: {resp[:80]!r}")
        raw.settimeout(self.timeout)
        self.sock = raw

    @staticmethod
    def _read_headers(s) -> bytes:
        buf = b""
        while b"\r\n\r\n" not in buf:
            ch = s.recv(1)
            if not ch:
                raise ConnectionError("соединение закрыто при рукопожатии")
            buf += ch
            if len(buf) > 16384:
                raise ConnectionError("слишком длинный ответ")
        return buf

    def _recvn(self, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            ch = self.sock.recv(n - len(buf))
            if not ch:
                raise WSClosed("сокет закрыт")
            buf += ch
        return buf

    def send(self, text: str, opcode: int = 1):
        data = text.encode() if isinstance(text, str) else text
        hdr = bytes([0x80 | opcode])
        n = len(data)
        if n < 126:
            hdr += bytes([0x80 | n])
        elif n < 65536:
            hdr += bytes([0x80 | 126]) + struct.pack("!H", n)
        else:
            hdr += bytes([0x80 | 127]) + struct.pack("!Q", n)
        mask = os.urandom(4)
        body = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        with self.lock:
            self.sock.sendall(hdr + mask + body)

    def recv(self) -> str:
        """Следующее текстовое сообщение (ping отвечается сам)."""
        parts, op0 = [], None
        while True:
            b1, b2 = self._recvn(2)
            fin, op = b1 & 0x80, b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack("!H", self._recvn(2))[0]
            elif n == 127:
                n = struct.unpack("!Q", self._recvn(8))[0]
            mask = self._recvn(4) if b2 & 0x80 else None
            data = self._recvn(n) if n else b""
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            if op == 8:
                raise WSClosed("сервер закрыл соединение")
            if op == 9:
                self.send(data, opcode=10)
                continue
            if op == 10:
                continue
            if op in (1, 2):
                op0 = op
                parts = [data]
            elif op == 0:
                parts.append(data)
            if fin and op0 is not None:
                return b"".join(parts).decode("utf-8", "replace")

    def close(self):
        try:
            if self.sock:
                self.send(b"", opcode=8)
                self.sock.close()
        except Exception:                                   # noqa: BLE001
            pass
        self.sock = None


# ═════════════════════════════ сборка свечей ═════════════════════════════
class MinuteBook:
    """
    Минутки по символам: массив (ts,o,h,l,c,v), последняя строка — текущая
    минута. Все изменения — под общим замком сервера.
    on_closed_update(symbol) вызывается вне замка при закрытии или изменении истории.
    """

    def __init__(self, bars: dict, lock: threading.Lock, on_closed_update=None):
        self.bars = bars            # ссылка на BARS сервера
        self.lock = lock
        self.on_closed_update = on_closed_update
        self.closed_watermark: dict[str, int] = {}
        self.closed_versions: dict[str, int] = {}
        self.dirty: set[str] = set()
        self.corrected_from: dict[str, int] = {}
        self.last_trade_ts: dict[str, int] = {}
        self.healed: set[str] = set()   # символы, где сверка докачала старую дыру

    def trade(self, sym: str, ts_ms: int, price: float, size: float):
        m = ts_ms // 60_000 * 60_000
        with self.lock:
            k = self.bars.get(sym)
            if k is None:
                return
            if len(k) and k[-1, 0] == m:
                row = k[-1]
                row[2] = max(row[2], price)
                row[3] = min(row[3], price)
                row[4] = price
                row[5] += size
            elif not len(k) or m > k[-1, 0]:
                # Bybit: open минутки = close предыдущей минутки (сверено с REST-kline
                # на живых данных — open из первой сделки расходился на 1 тик)
                o = float(k[-1, 4]) if len(k) and k[-1, 0] == m - 60_000 else price
                row = [[m, o, max(o, price), min(o, price), price, size]]
                self.bars[sym] = np.vstack([k, row]) if len(k) else np.array(row, float)
            else:
                return                                      # старая сделка — минуту уже сверили
            self.last_trade_ts[sym] = max(self.last_trade_ts.get(sym, 0), ts_ms)
            self.dirty.add(sym)

    def confirm(self, sym: str, rows: np.ndarray, *, ws_closed: bool = False):
        """REST-минутки поверх сделок; ws_closed=True удостоверяет закрытие всех rows."""
        if rows is None or not len(rows):
            return
        notify = False
        with self.lock:
            k = self.bars.get(sym)
            if k is None:
                return
            boundary = int(time.time() * 1000) // 60_000 * 60_000
            closed_rows = rows if ws_closed else rows[rows[:, 0] < boundary]
            in_range = (k[(k[:, 0] >= rows[0, 0]) & (k[:, 0] <= rows[-1, 0])]
                        if len(k) else np.empty((0, rows.shape[1])))
            closed_old = in_range[(in_range[:, 0] < boundary) |
                                  (ws_closed & np.isin(in_range[:, 0], rows[:, 0]))]
            changed = not np.array_equal(closed_old, closed_rows)
            if changed:
                common = min(len(closed_old), len(closed_rows))
                differences = np.flatnonzero(
                    np.any(closed_old[:common] != closed_rows[:common], axis=1))
                if len(differences):
                    i = differences[0]
                    first_changed = int(min(closed_old[i, 0], closed_rows[i, 0]))
                elif len(closed_old) > common:
                    first_changed = int(closed_old[common, 0])
                else:
                    first_changed = int(closed_rows[common, 0])
                self.corrected_from[sym] = min(self.corrected_from.get(sym, first_changed), first_changed)
            if len(closed_rows):
                latest = int(np.max(closed_rows[:, 0]))
                watermark = self.closed_watermark.get(sym)
                notify = changed or watermark is None or latest > watermark
                self.closed_watermark[sym] = latest if watermark is None else max(watermark, latest)
            else:
                notify = changed
            if not len(k):
                self.bars[sym] = rows.copy()
                self.dirty.add(sym)
            else:
                first = rows[0, 0]
                keep = k[k[:, 0] < first]
                tail = k[k[:, 0] > rows[-1, 0]]        # минуты новее подтверждённых — оставить
                merged = np.vstack([keep, rows, tail]) if len(tail) else np.vstack([keep, rows])
                self.bars[sym] = merged
                self.dirty.add(sym)
            k = self.bars[sym]
            if len(k) > 2 and sym in self.corrected_from and self.corrected_from[sym] < k[-2, 0]:
                self.healed.add(sym)
            if notify:
                self.closed_versions[sym] = self.closed_versions.get(sym, 0) + 1
        if notify and self.on_closed_update is not None:
            self.on_closed_update(sym)


def last_tf_bar(k: np.ndarray, minutes: int) -> dict | None:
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
            "low": float(r[:, 3].min()), "close": float(r[-1, 4]), "volume": float(r[:, 5].sum())}


# ═════════════════════════════ режимы и переключение ═════════════════════════════
class LiveFeed:
    """
    Менеджер живых данных. Снаружи нужны:
        book      — MinuteBook
        fetch_1m  — функция REST-минуток (symbol, start_ms, end_ms) → np.ndarray
        http_json — функция GET → dict (для recent-trade)
        api       — базовый URL REST
    """

    def __init__(self, symbols, book: MinuteBook, fetch_1m, http_json, api: str,
                 ws_urls=None, proxy: str | None = None, use_ws: bool = True, log=print,
                 rest_period: float = 1.0, poll_period: float = 15.0, confirm_period: float = 60.0,
                 ws_retry: float = 120.0, stale: float = 45.0, ping: float = 20.0):
        self.symbols = list(symbols)
        self.book = book
        self.fetch_1m = fetch_1m
        self.http_json = http_json
        self.api = api
        self.ws_urls = list(ws_urls or WS_URLS)
        self.proxy = proxy if proxy is not None else (os.environ.get("HTTPS_PROXY") or
                                                       os.environ.get("https_proxy"))
        self.use_ws = use_ws
        self.log = log
        self.rest_period, self.poll_period = rest_period, poll_period
        self.confirm_period, self.ws_retry = confirm_period, ws_retry
        self.stale, self.ping = stale, ping
        self.mode = "start"
        self.mode_since = time.time()
        self.last_msg = 0.0
        self.reconnects = 0
        self.ws_url = None
        self.errors: list[str] = []
        self.stop = threading.Event()
        self._seen: dict[str, list] = {s: [] for s in self.symbols}   # execId недавних сделок
        self._rest_fail = 0
        self._holes_tried: dict[str, set[int]] = {}   # дыры в минутках, которые уже докачивали

    # ── статус для дашборда ──
    def status(self) -> dict:
        age = time.time() - self.last_msg if self.last_msg else None
        return {"mode": self.mode, "age": None if age is None else round(age, 1),
                "url": self.ws_url, "reconnects": self.reconnects,
                "since": int(self.mode_since), "error": self.errors[-1] if self.errors else None}

    def _set_mode(self, m, url=None):
        if m != self.mode:
            self.log(f"живые данные: {self.mode} → {m}" + (f" ({url})" if url else ""))
            self.mode, self.mode_since = m, time.time()
        self.ws_url = url

    def _err(self, text):
        self.errors = (self.errors + [text])[-10:]

    # ── докачка/сверка минуток через REST ──
    def confirm_rest(self, minutes_back: int = 3, lookback_min: int = 1440):
        now = int(time.time() * 1000)
        for sym in self.symbols:
            k = self.book.bars.get(sym)
            if k is None or not len(k):
                continue
            # последние минуты (собранные из сделок) заменяем официальными
            since = int(k[-1, 0]) - minutes_back * 60_000
            # дыры за последние сутки (сон, обрыв связи): докачать с начала самой ранней;
            # каждую пробуем один раз — бывают законные (биржа закрыта на выходных)
            t = k[k[:, 0] >= k[-1, 0] - lookback_min * 60_000, 0]
            tried = self._holes_tried.setdefault(sym, set())
            holes = [int(h) for h in t[:-1][np.diff(t) > 60_000] if int(h) not in tried]
            if holes:
                since = min(since, min(holes))
                tried.update(holes)
            try:
                rows = self.fetch_1m(sym, since, now, verbose=False)
            except Exception as exc:                        # noqa: BLE001
                self._err(f"REST-минутки {sym}: {exc}")
                continue
            self.book.confirm(sym, rows)

    # ── WebSocket ──
    def _ws_session(self, url: str) -> bool:
        """Одна сессия. True — была живая (получали данные), False — не подключились."""
        ws = WSClient(url, timeout=10, proxy=self.proxy)
        try:
            ws.connect()
        except Exception as exc:                            # noqa: BLE001
            self._err(f"{url}: {exc}")
            return False
        args = []
        for s in self.symbols:
            args += [f"publicTrade.{s}", f"kline.1.{s}"]
        for i in range(0, len(args), 10):
            ws.send(json.dumps({"op": "subscribe", "args": args[i:i + 10]}))
        self._set_mode("ws" if url == self.ws_urls[0] else "ws-alt", url)
        self.confirm_rest(minutes_back=5)                   # закрыть дыру за время без связи
        got = False
        last_ping = time.time()
        self.last_msg = time.time()
        ws.sock.settimeout(1.0)
        try:
            while not self.stop.is_set():
                if time.time() - last_ping >= self.ping:
                    ws.send('{"op":"ping"}')
                    last_ping = time.time()
                if time.time() - self.last_msg > self.stale:
                    raise WSClosed(f"нет данных {self.stale:.0f} с")
                try:
                    msg = ws.recv()
                except socket.timeout:
                    continue
                self.last_msg = time.time()
                got = True
                self.on_message(msg)
        except Exception as exc:                            # noqa: BLE001
            self._err(f"{url}: {exc}")
        finally:
            ws.close()
        return got

    def on_message(self, msg: str):
        try:
            d = json.loads(msg)
        except ValueError:
            return
        topic = d.get("topic", "")
        if topic.startswith("publicTrade."):
            sym = topic.split(".", 1)[1]
            for t in d.get("data", []):
                self.book.trade(sym, int(t["T"]), float(t["p"]), float(t["v"]))
        elif topic.startswith("kline.1."):
            sym = topic.split(".", 2)[2]
            rows = [[int(x["start"]), float(x["open"]), float(x["high"]), float(x["low"]),
                     float(x["close"]), float(x["volume"])] for x in d.get("data", []) if x.get("confirm")]
            if rows:
                self.book.confirm(sym, np.array(rows, float), ws_closed=True)

    # ── быстрый REST ──
    def rest_step(self):
        ok = 0
        for sym in self.symbols:
            try:
                res = self.http_json(f"{self.api}/market/recent-trade?category=linear&symbol={sym}&limit=1000")
                lst = (res.get("result") or {}).get("list") or []
            except Exception as exc:                        # noqa: BLE001
                self._err(f"recent-trade {sym}: {exc}")
                continue
            ok += 1
            seen = self._seen.setdefault(sym, [])
            known = set(seen)
            fresh = [t for t in lst if t.get("execId") not in known]
            for t in sorted(fresh, key=lambda t: int(t["time"])):
                self.book.trade(sym, int(t["time"]), float(t["price"]), float(t["size"]))
            seen.extend(t.get("execId") for t in fresh)
            del seen[:-3000]
        if ok:
            self.last_msg = time.time()
            self._rest_fail = 0
        else:
            self._rest_fail += 1
        return ok > 0

    # ── главный цикл ──
    def run(self):
        last_confirm = 0.0
        while not self.stop.is_set():
            if self.use_ws:
                for url in self.ws_urls:
                    if self.stop.is_set():
                        return
                    backoff = 1.0
                    while not self.stop.is_set():
                        alive = self._ws_session(url)
                        if not alive:
                            break                           # к следующему домену / REST
                        self.reconnects += 1
                        time.sleep(backoff + random.random() * 0.5)
                        backoff = min(backoff * 2, 15)
            # WebSocket недоступен — быстрый REST, периодически пробуем WS снова
            self._set_mode("rest")
            self.confirm_rest(minutes_back=5)
            t_end = time.time() + (self.ws_retry if self.use_ws else float("inf"))
            while not self.stop.is_set() and time.time() < t_end:
                if self.mode == "rest":
                    if not self.rest_step() and self._rest_fail >= 5:
                        self._set_mode("poll")
                    period = self.rest_period
                else:                                       # poll: старый режим
                    self.confirm_rest(minutes_back=1)
                    self.last_msg = time.time()
                    if self.rest_step():
                        self._set_mode("rest")
                    period = self.poll_period
                if time.time() - last_confirm >= self.confirm_period:
                    self.confirm_rest()
                    last_confirm = time.time()
                self.stop.wait(period)

    def confirm_loop(self):
        """Сверка минуток с REST раз в минуту во всех режимах."""
        while not self.stop.wait(self.confirm_period):
            if self.mode in ("ws", "ws-alt"):
                self.confirm_rest()
