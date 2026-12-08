#!/usr/bin/env python3
"""
Сквозная проверка сервера (нужна сеть, ~2–3 мин): поднимает dal_server.py,
читает поток /api/stream и проверяет, что свечи приходят часто и режим верный.

  1. Обычный запуск — режим ws, ≥ 10 обновлений свечей за 10 с.
  2. WebSocket «заблокирован» (--ws-url на закрытый порт) — режим rest,
     обновления всё равно идут.
  3. /api/tick (запасной опрос) отдаёт тот же последний бар и статус режима.

    python3 tests/test_server_live.py
Код выхода 2 — нет сети (пропущено).
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    return p


def start(extra):
    port = free_port()
    p = subprocess.Popen([sys.executable, "dal_server.py", "--symbols", "BTCUSDT", "--port", str(port),
                          "--markup", "3600"] + extra, cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    base = f"http://127.0.0.1:{port}"
    t = time.time()
    while time.time() - t < 240:
        if p.poll() is not None:
            raise RuntimeError("сервер упал:\n" + p.stdout.read()[-2000:])
        try:
            st = json.load(urllib.request.urlopen(base + "/api/status", timeout=2))
            if st.get("symbols"):
                return p, base
        except Exception:                                  # noqa: BLE001
            time.sleep(1)
    p.kill()
    raise RuntimeError("сервер не поднялся за 240 с")


def read_stream(base, seconds):
    events = []
    r = urllib.request.urlopen(base + "/api/stream", timeout=20)
    t = time.time()
    buf = b""
    while time.time() - t < seconds:
        line = r.readline()
        if line.startswith(b"data: "):
            events.append((time.time(), json.loads(line[6:])))
    r.close()
    return events


def scenario(name, extra, want_mode, settle=6, listen=10):
    print(f"── {name}")
    p, base = start(extra)
    ok = True
    try:
        time.sleep(settle)
        ev = read_stream(base, listen)
        bars = [e for e in ev if e[1].get("last", {}).get("BTCUSDT")]
        modes = {e[1]["live"]["mode"] for e in ev if e[1].get("live")}
        print(f"   событий {len(ev)}, со свечами {len(bars)}, режимы {modes}")
        if want_mode not in modes:
            print(f"   FAIL ожидался режим {want_mode}"); ok = False
        need = 10 if want_mode.startswith("ws") else 4
        if len(bars) < need:
            print(f"   FAIL мало обновлений свечей: {len(bars)} < {need}"); ok = False
        tick = json.load(urllib.request.urlopen(base + "/api/tick", timeout=5))
        if tick.get("live", {}).get("mode") != want_mode:
            print("   FAIL /api/tick не отдаёт режим"); ok = False
        last_stream = bars[-1][1]["last"]["BTCUSDT"]["5"][-1] if bars else None
        last_tick = tick["last"]["BTCUSDT"]["5"][-1]
        if last_stream and abs(last_tick["time"] - last_stream["time"]) > 60:
            print("   FAIL /api/tick и поток расходятся по времени бара"); ok = False
        snap = json.load(urllib.request.urlopen(base + "/api/snapshot", timeout=30))
        c5 = snap["symbols"]["BTCUSDT"]["candles"]["5"]
        times = [c["time"] for c in c5]
        if times != sorted(set(times)):
            print("   FAIL свечи 5м не по порядку или с дублями"); ok = False
        gaps = [b - a for a, b in zip(times, times[1:]) if b - a != 300]
        if gaps:
            print(f"   FAIL дыры в 5м свечах: {gaps[:5]}"); ok = False
        print("   ok" if ok else "")
    finally:
        p.terminate()
        try:
            p.wait(10)
        except Exception:                                  # noqa: BLE001
            p.kill()
    return ok


def main():
    from dal_levels import http_json, API
    try:
        http_json(f"{API}/market/time")
    except Exception as e:                                 # noqa: BLE001
        print("нет сети до Bybit — пропущено:", e)
        sys.exit(2)
    fails = 0
    fails += not scenario("обычный запуск (WebSocket)", [], "ws")
    fails += not scenario("WebSocket заблокирован → быстрый REST",
                          ["--ws-url", "ws://127.0.0.1:1/blocked"], "rest")
    print("\nИТОГ:", "всё зелёное" if not fails else f"провалов: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
