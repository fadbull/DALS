#!/usr/bin/env python3
"""Offline tests for markup scheduling and publication."""
import copy
import json
import os
import sys
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import dal_server as server  # noqa: E402
import dal_levels_data as data  # noqa: E402
import dal_scheduler  # noqa: E402
from dal_scheduler import MarkupScheduler  # noqa: E402
from dal_live import MinuteBook  # noqa: E402
from dal_tools import build_tools as real_build_tools  # noqa: E402


def bars():
    return np.array([[i * 60000, 1, 2, 1, 2, 1] for i in range(1001)], dtype=float)


def levels():
    return {f: {"from": 0, "to": 1, "VAH": 2, "POC": 1, "VAL": 0,
                "complete": True, "bars": 1} for f in server.FAMILIES}


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.saved = (server.STATE, server.BARS, server.META, server.BOOK,
                      server.MARKUP_INFO, server.FEED)
        server.STATE = {"symbols": {"BTC": {"candles": {"5": [{"time": 1}]},
                                             "tools": {"old": True}}},
                        "markupRev": 4, "ts": 0, "config": {},
                        "stateVersion": 7, "resetVersion": 0}
        server.BARS = {"BTC": bars()}
        server.META = {"BTC": {"precision": 2, "tick": 0.01}}
        server.BOOK = SimpleNamespace(closed_versions={"BTC": 1})
        server.MARKUP_INFO = {"BTC": {"publishedVersion": 1, "error": None}}
        self.args = SimpleNamespace(rows=150, va=72)
        self.patchers = [
            patch.object(server, "compute_levels", side_effect=lambda *a: levels()),
            patch.object(server, "span_label", return_value="span"),
            patch.object(server, "fetch_daily", return_value=[{"time": 1}]),
            patch.object(server, "fetch_klines", return_value=bars()[:1]),
            patch.object(server, "build_tools", return_value={"new": True}),
        ]
        for p in self.patchers:
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        (server.STATE, server.BARS, server.META, server.BOOK,
         server.MARKUP_INFO, server.FEED) = self.saved

    def test_version_change_during_calculation_does_not_publish(self):
        before = copy.deepcopy(server.STATE["symbols"]["BTC"])

        def calculate(*args):
            server.BOOK.closed_versions["BTC"] += 1
            return levels()

        with patch.object(server, "compute_levels", side_effect=calculate):
            result = server.refresh_markup(["BTC"], self.args)
        self.assertFalse(result["BTC"])
        self.assertEqual(server.STATE["symbols"]["BTC"], before)
        self.assertEqual(server.STATE["markupRev"], 4)
        self.assertTrue(server.tick_payload()["markupStatus"]["BTC"]["stale"])

    def test_transport_error_does_not_replace_successful_markup(self):
        before = copy.deepcopy(server.STATE["symbols"]["BTC"])
        with patch.object(server, "fetch_daily", data.fetch_daily), \
             patch.object(data, "http_json", side_effect=ConnectionError("offline")):
            self.assertFalse(server.refresh_markup(["BTC"], self.args)["BTC"])
        self.assertEqual(server.STATE["symbols"]["BTC"], before)
        self.assertEqual(server.STATE["markupRev"], 4)
        status = server.tick_payload()["markupStatus"]["BTC"]
        self.assertTrue(status["stale"])
        self.assertIn("offline", status["error"])

    def test_valid_empty_long_history_uses_minute_fallback(self):
        response = {"retCode": 0, "result": {"list": []}}
        server.STATE["symbols"] = {}
        with patch.object(server, "fetch_daily", data.fetch_daily), \
             patch.object(server, "fetch_klines", data.fetch_klines), \
             patch.object(data, "http_json", return_value=response), \
             patch.object(server, "build_tools", wraps=real_build_tools), \
             patch.object(server.time, "time", return_value=1001 * 60):
            self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
        self.assertIn("structure", server.STATE["symbols"]["BTC"]["tools"])
        self.assertTrue(server.STATE["symbols"]["BTC"]["candles"]["1440"])
        self.assertTrue(server.STATE["symbols"]["BTC"]["candles"]["10080"])
        status = server.tick_payload()["markupStatus"]["BTC"]
        self.assertTrue(status["stale"])
        self.assertIsNone(status["error"])
        self.assertEqual(status["historyMissing"], ["daily", "weekly", "h4", "dailyLong"])
        self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
        self.assertFalse(server.tick_payload()["markupStatus"]["BTC"]["stale"])

    def test_strict_http_timeout_and_default_compatibility(self):
        response = {"retCode": 0, "result": {"list": []}}
        for fetch, args in ((data.fetch_daily, ("BTC",)), (data.fetch_klines, ("BTC", "W"))):
            with self.subTest(fetch=fetch.__name__):
                with patch.object(data, "http_json", return_value=response) as http:
                    self.assertEqual(len(fetch(*args, strict=True)), 0)
                    self.assertEqual(http.call_args.kwargs, {"retries": 1, "timeout": 5})
                with patch.object(data, "http_json", return_value=response) as http:
                    self.assertEqual(len(fetch(*args)), 0)
                    self.assertEqual(http.call_args.kwargs, {})
                with patch.object(data, "http_json", side_effect=TimeoutError("timeout")):
                    self.assertEqual(len(fetch(*args)), 0)
                    with self.assertRaises(TimeoutError):
                        fetch(*args, strict=True)
                response_error = {"retCode": 10006, "retMsg": "rate limited", "result": {}}
                with patch.object(data, "http_json", return_value=response_error):
                    self.assertEqual(len(fetch(*args)), 0)
                    with self.assertRaisesRegex(RuntimeError, "10006"):
                        fetch(*args, strict=True)

    def test_strict_fetch_uses_one_real_http_attempt(self):
        with patch.object(data.urllib.request, "urlopen", side_effect=TimeoutError("timeout")) as request, \
             patch.object(data.time, "sleep"):
            with self.assertRaisesRegex(RuntimeError, "timeout"):
                data.fetch_daily("BTC", strict=True)
        self.assertEqual(request.call_count, 1)
        self.assertEqual(request.call_args.kwargs["timeout"], 5)

    def test_four_hour_timeout_preserves_previous_markup(self):
        before = copy.deepcopy(server.STATE["symbols"]["BTC"])
        row = ["0", "1", "2", "1", "2", "1"]

        def http(url, **kwargs):
            if "interval=240" in url:
                raise TimeoutError("4h timeout")
            return {"retCode": 0, "result": {"list": [row]}}

        with patch.object(server, "fetch_daily", data.fetch_daily), \
             patch.object(server, "fetch_klines", data.fetch_klines), \
             patch.object(data, "http_json", side_effect=http):
            self.assertFalse(server.refresh_markup(["BTC"], self.args)["BTC"])
        self.assertEqual(server.STATE["symbols"]["BTC"], before)
        self.assertIn("4h timeout", server.tick_payload()["markupStatus"]["BTC"]["error"])

    def test_api_error_is_not_treated_as_empty_history(self):
        response = {"retCode": 10006, "retMsg": "rate limited", "result": {}}
        with patch.object(server, "fetch_daily", data.fetch_daily), \
             patch.object(data, "http_json", return_value=response):
            self.assertFalse(server.refresh_markup(["BTC"], self.args)["BTC"])
        self.assertIn("10006", server.tick_payload()["markupStatus"]["BTC"]["error"])
        self.assertEqual(server.STATE["symbols"]["BTC"]["tools"], {"old": True})

    def test_error_then_recovery_and_live_candles(self):
        before = copy.deepcopy(server.STATE["symbols"]["BTC"])
        with patch.object(server, "build_tools", side_effect=RuntimeError("broken")):
            self.assertFalse(server.refresh_markup(["BTC"], self.args)["BTC"])
        self.assertEqual(server.STATE["symbols"]["BTC"], before)
        self.assertEqual(server.tick_payload()["markupStatus"]["BTC"]["error"], "broken")

        def calculate(*args):
            self.assertFalse(server.LOCK.locked())
            with server.LOCK:
                server.STATE["symbols"]["BTC"]["candles"]["5"].append({"time": 2})
            return levels()

        with patch.object(server, "compute_levels", side_effect=calculate):
            self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
        self.assertEqual(server.STATE["symbols"]["BTC"]["candles"]["5"], [{"time": 1}, {"time": 2}])
        self.assertEqual(server.STATE["symbols"]["BTC"]["tools"], {"new": True})
        self.assertEqual(server.STATE["markupRev"], 5)
        self.assertFalse(server.tick_payload()["markupStatus"]["BTC"]["stale"])

    def test_daily_history_refresh_preserves_live_changes(self):
        candles = server.STATE["symbols"]["BTC"]["candles"]
        candles["1440"] = [{"time": 0, "close": 1}, {"time": 86400, "close": 2},
                           {"time": 172800, "close": 3}]
        fresh = [{"time": 0, "close": 10}, {"time": 86400, "close": 20},
                 {"time": 172800, "close": 30}]
        with patch.object(server, "fetch_daily", return_value=fresh), \
             patch.object(server.time, "time", return_value=3 * 86400 - 1):
            self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
            candles = server.STATE["symbols"]["BTC"]["candles"]
            self.assertEqual([x["close"] for x in candles["1440"]], [10, 20, 3])

            def calculate(*args):
                candles["1440"][-1] = {"time": 172800, "close": 99}
                return levels()

            with patch.object(server, "compute_levels", side_effect=calculate):
                self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
        candles = server.STATE["symbols"]["BTC"]["candles"]
        self.assertEqual([x["close"] for x in candles["1440"]], [10, 20, 99])

    def test_weekly_history_correction_and_concurrent_changes(self):
        week = 7 * 86400
        times = [4 * 86400 + n * week for n in range(3)]
        candles = server.STATE["symbols"]["BTC"]["candles"]
        candles["10080"] = [{"time": t, "close": n + 1} for n, t in enumerate(times)]
        weekly = np.array([[t * 1000, 1, 200, 1, (n + 1) * 10, 1]
                           for n, t in enumerate(times)])

        def fetch(sym, interval, count, *, strict):
            return weekly if interval == "W" else bars()[:1]

        with patch.object(server.time, "time", return_value=times[-1] + 3600), \
             patch.object(server, "fetch_klines", side_effect=fetch):
            self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
            candles = server.STATE["symbols"]["BTC"]["candles"]
            self.assertEqual([x["close"] for x in candles["10080"]], [10, 20, 3])

            def concurrent_fetch(sym, interval, count, *, strict):
                if interval == "W":
                    candles["10080"][1] = {"time": times[1], "close": 99}
                    candles["10080"][2] = {"time": times[2], "close": 77}
                return fetch(sym, interval, count, strict=strict)

            with patch.object(server, "fetch_klines", side_effect=concurrent_fetch):
                self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
        candles = server.STATE["symbols"]["BTC"]["candles"]
        self.assertEqual([x["close"] for x in candles["10080"]], [10, 99, 77])

    def test_partial_calculation_failure_preserves_previous_markup(self):
        before = copy.deepcopy(server.STATE["symbols"]["BTC"])
        with patch.object(server, "build_tools",
                          return_value={"structure": {"5": {"error": "failed"}}}):
            self.assertFalse(server.refresh_markup(["BTC"], self.args)["BTC"])
        self.assertEqual(server.STATE["symbols"]["BTC"], before)
        self.assertIn("structure 5: failed", server.tick_payload()["markupStatus"]["BTC"]["error"])

    def test_unexpected_error_is_reported_for_retry(self):
        with patch.object(server, "refresh_markup", side_effect=ValueError("unexpected")):
            self.assertFalse(server.scheduled_markup("BTC", self.args))
        status = server.tick_payload()["markupStatus"]["BTC"]
        self.assertTrue(status["stale"])
        self.assertEqual(status["error"], "unexpected")
        self.assertEqual(server.STATE["markupRev"], 4)

    def test_published_tools_match_real_offline_calculation(self):
        k = server.BARS["BTC"]
        daily = [{"time": 0, "open": 1, "high": 2, "low": 1, "close": 2}]
        expected = real_build_tools(k, 1001 * 60000, daily, k[:1], k[:1], k[:1])

        def calculate(*args):
            self.assertFalse(server.LOCK.locked())
            return real_build_tools(*args)

        with patch.object(server, "build_tools", side_effect=calculate), \
             patch.object(server, "fetch_daily", return_value=daily), \
             patch.object(server.time, "time", return_value=1001 * 60):
            self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
        self.assertEqual(server.STATE["symbols"]["BTC"]["tools"], expected)

    def test_slow_calculation_retries_corrected_history(self):
        entered = threading.Event()
        release = threading.Event()
        finished = threading.Event()
        inputs = []

        def calculate(k, *args):
            inputs.append(k[10, 4])
            if len(inputs) == 1:
                entered.set()
                self.assertTrue(release.wait(2))
            return levels()

        def work(sym):
            result = server.refresh_markup([sym], self.args)[sym]
            if result:
                finished.set()
            return result

        scheduler = MarkupScheduler(["BTC"], work, 60, retry_delay=0.1, stale_delay=0.1)
        server.BOOK = MinuteBook(server.BARS, server.LOCK, on_closed_update=scheduler.notify)
        with patch.object(server, "compute_levels", side_effect=calculate):
            thread = threading.Thread(target=scheduler.run)
            thread.start()
            try:
                scheduler.notify("BTC")
                self.assertTrue(entered.wait(2))
                correction = server.BARS["BTC"][10:11].copy()
                correction[0, 4] = 9
                server.BOOK.confirm("BTC", correction, ws_closed=True)
                self.assertEqual(server.STATE["markupRev"], 4)
                release.set()
                self.assertTrue(finished.wait(2))
            finally:
                release.set()
                scheduler.stop()
                thread.join(2)
        self.assertEqual(inputs, [2, 9])
        self.assertEqual(server.STATE["markupRev"], 5)
        self.assertFalse(server.tick_payload()["markupStatus"]["BTC"]["stale"])

    def test_initial_book_none_and_missed_notification(self):
        server.BOOK = None
        self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        self.assertFalse(server.tick_payload()["markupStatus"]["BTC"]["stale"])
        corrected = server.BARS["BTC"][100:101].copy()
        corrected[0, 4] = 9
        server.BOOK.confirm("BTC", corrected, ws_closed=True)
        self.assertTrue(server.tick_payload()["markupStatus"]["BTC"]["stale"])
        self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
        self.assertFalse(server.tick_payload()["markupStatus"]["BTC"]["stale"])

    def test_snapshot_is_consistent_and_writes_outside_lock(self):
        handler = object.__new__(server.Handler)
        handler.path = "/api/snapshot"
        received = []

        def receive(payload):
            self.assertFalse(server.LOCK.locked())
            received.append(json.loads(json.dumps(payload)))

        handler._json = receive
        handler.do_GET()
        snapshot = received[0]
        self.assertEqual(set(snapshot), {"ts", "markupRev", "config", "symbols", "markupStatus",
                                         "instanceId", "stateVersion", "baseVersion"})
        self.assertEqual(snapshot["markupRev"], 4)
        self.assertEqual(snapshot["symbols"]["BTC"]["tools"], {"old": True})
        self.assertFalse(snapshot["markupStatus"]["BTC"]["stale"])

    def test_snapshot_and_tick_expose_atomic_version_and_instance(self):
        handler = object.__new__(server.Handler)
        handler.path = "/api/snapshot"
        received = []
        handler._json = received.append
        with patch.object(server, "INSTANCE_ID", "boot-a", create=True):
            handler.do_GET()
            tick = server.tick_payload()
            self.assertEqual(received[0].get("instanceId"), "boot-a")
            self.assertEqual(tick.get("instanceId"), "boot-a")
            self.assertEqual(received[0].get("stateVersion"), 7)
            self.assertEqual(tick.get("stateVersion"), 7)
            self.assertIn("baseVersion", received[0])
            self.assertIsNone(received[0]["baseVersion"])
            self.assertIsNone(tick["baseVersion"])
            handler.path = "/api/status"
            handler.do_GET()
            self.assertEqual(received[1]["instanceId"], "boot-a")
            self.assertEqual(received[1]["stateVersion"], 7)
            self.assertIsNone(received[1]["baseVersion"])
            self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
            self.assertGreater(server.tick_payload()["stateVersion"], 7)
        with patch.object(server, "INSTANCE_ID", "boot-b", create=True):
            self.assertEqual(server.tick_payload().get("instanceId"), "boot-b")

    def test_snapshot_keeps_data_from_its_version(self):
        handler = object.__new__(server.Handler)
        handler.path = "/api/snapshot"
        received = []
        handler._json = received.append
        handler.do_GET()
        server.STATE["symbols"]["BTC"]["candles"]["5"][0]["time"] = 99
        server.STATE["stateVersion"] += 1
        self.assertEqual(received[0]["stateVersion"], 7)
        self.assertEqual(received[0]["symbols"]["BTC"]["candles"]["5"][0]["time"], 1)

    def test_status_changes_do_not_claim_a_new_data_version(self):
        with patch.object(server, "build_tools", side_effect=RuntimeError("offline")):
            self.assertFalse(server.refresh_markup(["BTC"], self.args)["BTC"])
        tick = server.tick_payload()
        self.assertEqual(tick["stateVersion"], 7)
        self.assertEqual(tick["markupStatus"]["BTC"]["error"], "offline")

    def test_stream_delta_versions_reveal_gaps_and_markup_reset(self):
        k = server.BARS["BTC"]
        server.STATE["symbols"]["BTC"]["candles"] = {
            str(m): [server.last_tf_bar(k, m)] for _, m in server.CHART_TFS
        }
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        with patch.object(server, "STREAM", {"seq": 0, "payload": None}), \
             patch.object(server, "INSTANCE_ID", "boot-a", create=True):
            server.emit_once(force=True)
            initial = copy.deepcopy(server.STREAM["payload"])
            server.BOOK.trade("BTC", int(k[-1, 0]) + 1, 3, 1)
            server.emit_once()
            first = copy.deepcopy(server.STREAM["payload"])
            server.BOOK.trade("BTC", int(k[-1, 0]) + 2, 4, 1)
            server.emit_once()
            second = copy.deepcopy(server.STREAM["payload"])
            server.emit_once(force=True)
            heartbeat = copy.deepcopy(server.STREAM["payload"])
            self.assertTrue(server.refresh_markup(["BTC"], self.args)["BTC"])
            server.emit_once(force=True)
            reset = copy.deepcopy(server.STREAM["payload"])
        self.assertEqual(initial.get("instanceId"), "boot-a")
        self.assertEqual(initial.get("stateVersion"), 7)
        self.assertIsNone(initial.get("baseVersion"))
        self.assertEqual(first.get("baseVersion"), initial["stateVersion"])
        self.assertGreater(first["stateVersion"], first["baseVersion"])
        self.assertEqual(second["baseVersion"], first["stateVersion"])
        self.assertNotEqual(second["baseVersion"], initial["stateVersion"])
        self.assertEqual(heartbeat["baseVersion"], heartbeat["stateVersion"])
        self.assertIsNone(reset["baseVersion"])
        self.assertGreater(reset["stateVersion"], heartbeat["stateVersion"])

    def test_handler_stream_links_initial_tick_to_new_event(self):
        k = server.BARS["BTC"]
        server.STATE["symbols"]["BTC"]["candles"] = {
            str(m): [server.last_tf_bar(k, m)] for _, m in server.CHART_TFS
        }
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        events = []

        class Output:
            def write(self, data):
                if data.startswith(b"data: "):
                    events.append(json.loads(data[6:]))
                    if len(events) == 1:
                        server.BOOK.trade("BTC", int(k[-1, 0]) + 1, 3, 1)
                        server.emit_once()
                    else:
                        raise OSError("end test")

            def flush(self):
                pass

        handler = object.__new__(server.Handler)
        handler.wfile = Output()
        handler.send_response = lambda *args: None
        handler.send_header = lambda *args: None
        handler.end_headers = lambda: None
        with patch.object(server, "STREAM", {"seq": 0, "payload": None}):
            server.emit_once(force=True)
            handler._stream()
        self.assertEqual(len(events), 2)
        self.assertIsNone(events[0]["baseVersion"])
        self.assertEqual(events[1]["baseVersion"], events[0]["stateVersion"])
        self.assertGreater(events[1]["stateVersion"], events[0]["stateVersion"])
        self.assertEqual(events[1]["instanceId"], events[0]["instanceId"])

    def test_history_rebuild_requires_new_snapshot(self):
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        with patch.object(server, "STREAM", {"seq": 0, "payload": None}):
            server.emit_once(force=True)
            before = server.STREAM["payload"]["stateVersion"]
            correction = server.BARS["BTC"][10:11].copy()
            correction[0, 4] = 8
            server.BOOK.confirm("BTC", correction, ws_closed=True)
            server.emit_once()
            event = server.STREAM["payload"]
        self.assertGreater(event["stateVersion"], before)
        self.assertIsNone(event["baseVersion"])
        self.assertEqual(event["markupRev"], 5)

    def test_recent_closed_corrections_reach_snapshot_and_reset_stream(self):
        for offset in (3, 4):
            with self.subTest(offset=offset):
                server.BARS["BTC"] = bars()
                k = server.BARS["BTC"]
                server.STATE["symbols"]["BTC"]["candles"] = {
                    str(m): server.resample(k, m, server.TF_BARS[m])
                    for _, m in server.CHART_TFS
                }
                server.BOOK = MinuteBook(server.BARS, server.LOCK)
                handler = object.__new__(server.Handler)
                handler.path = "/api/snapshot"
                snapshots = []
                handler._json = snapshots.append
                with patch.object(server, "STREAM", {"seq": 0, "payload": None}):
                    server.emit_once(force=True)
                    old_rev = server.STATE["markupRev"]
                    old_version = server.STATE["stateVersion"]
                    correction = k[-offset:-offset + 1].copy()
                    correction[0, 2] = correction[0, 4] = 77 + offset
                    timestamp = int(correction[0, 0]) // 1000
                    server.BOOK.confirm("BTC", correction, ws_closed=True)
                    server.emit_once()
                    event = server.STREAM["payload"]
                    handler.do_GET()
                candle = next(bar for bar in snapshots[0]["symbols"]["BTC"]["candles"]["1"]
                              if bar["time"] == timestamp)
                self.assertEqual(candle["close"], 77 + offset)
                self.assertGreater(snapshots[0]["markupRev"], old_rev)
                self.assertGreater(snapshots[0]["stateVersion"], old_version)
                self.assertIsNone(event["baseVersion"])

    def test_correction_ages_out_while_other_symbol_rebuilds(self):
        server.BARS["ETH"] = bars()
        for sym in ("BTC", "ETH"):
            server.STATE["symbols"][sym] = {
                "candles": {str(m): server.resample(server.BARS[sym], m, server.TF_BARS[m])
                            for _, m in server.CHART_TFS},
                "tools": {},
            }
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        server.BOOK.healed.add("ETH")
        original_resample = server.resample
        called = []
        correction = server.BARS["BTC"][-2:-1].copy()
        correction[0, 2] = correction[0, 4] = 77
        timestamp = int(correction[0, 0]) // 1000
        last_ms = int(server.BARS["BTC"][-1, 0])

        def resample(k, minutes, limit):
            if not called:
                called.append(True)
                server.BOOK.confirm("BTC", correction, ws_closed=True)
                server.BOOK.trade("BTC", last_ms + 60000, 3, 1)
                server.BOOK.trade("BTC", last_ms + 120000, 4, 1)
            return original_resample(k, minutes, limit)

        with patch.object(server, "STREAM", {"seq": 0, "payload": None}), \
             patch.object(server, "resample", side_effect=resample):
            server.emit_once()
            server.emit_once()
            event = server.STREAM["payload"]
        candle = next(bar for bar in server.STATE["symbols"]["BTC"]["candles"]["1"]
                      if bar["time"] == timestamp)
        self.assertEqual(candle["close"], 77)
        self.assertIsNone(event["baseVersion"])

    def test_removed_closed_minute_is_removed_from_snapshot(self):
        k = server.BARS["BTC"]
        server.STATE["symbols"]["BTC"]["candles"] = {
            str(m): server.resample(k, m, server.TF_BARS[m]) for _, m in server.CHART_TFS
        }
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        removed = int(k[-3, 0]) // 1000
        with patch.object(server, "STREAM", {"seq": 0, "payload": None}):
            server.emit_once(force=True)
            server.BOOK.confirm("BTC", k[-4:-1:2].copy(), ws_closed=True)
            server.emit_once()
            event = server.STREAM["payload"]
        timestamps = [bar["time"] for bar in server.STATE["symbols"]["BTC"]["candles"]["1"]]
        self.assertNotIn(removed, timestamps)
        self.assertIsNone(event["baseVersion"])

    def test_unchanged_old_confirmation_and_open_update_do_not_rebuild(self):
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        k = server.BARS["BTC"]
        original_rev = server.STATE["markupRev"]
        with patch.object(server, "resample", wraps=server.resample) as rebuild:
            with patch("dal_live.time.time", return_value=(k[-1, 0] + 1000) / 1000):
                server.BOOK.confirm("BTC", k[-12:-2].copy())
            server.emit_once()
            current = server.BARS["BTC"][-1:].copy()
            current[0, 4] = 9
            with patch("dal_live.time.time", return_value=(current[0, 0] + 1000) / 1000):
                server.BOOK.confirm("BTC", current)
            server.emit_once()
            recent = server.BARS["BTC"][-12:-1].copy()
            recent[-1, 2] = recent[-1, 4] = 17
            timestamp = int(recent[-1, 0]) // 1000
            server.BOOK.confirm("BTC", recent, ws_closed=True)
            server.emit_once()
        self.assertEqual(server.STATE["markupRev"], original_rev)
        rebuild.assert_not_called()
        candle = next(bar for bar in server.STATE["symbols"]["BTC"]["candles"]["1"]
                      if bar["time"] == timestamp)
        self.assertEqual(candle["close"], 17)

    def test_new_candles_during_rebuild_are_not_dropped(self):
        k = server.BARS["BTC"]
        server.STATE["symbols"]["BTC"]["candles"] = {
            str(m): server.resample(k, m, server.TF_BARS[m]) for _, m in server.CHART_TFS
        }
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        server.BOOK.healed.add("BTC")
        original_resample = server.resample
        called = []
        last_ms = int(k[-1, 0])

        def resample(data, minutes, limit):
            if not called:
                called.append(True)
                for n in (1, 2, 3):
                    server.BOOK.trade("BTC", last_ms + n * 60000, n + 2, 1)
            return original_resample(data, minutes, limit)

        with patch.object(server, "STREAM", {"seq": 0, "payload": None}), \
             patch.object(server, "resample", side_effect=resample):
            server.emit_once()
            server.emit_once()
            event = server.STREAM["payload"]
        candles = server.STATE["symbols"]["BTC"]["candles"]["1"]
        for n in (1, 2, 3):
            candle = next(bar for bar in candles if bar["time"] == (last_ms + n * 60000) // 1000)
            self.assertEqual(candle["close"], n + 2)
        self.assertIsNone(event["baseVersion"])

    def test_pruned_history_requires_new_snapshot(self):
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        server.STATE["symbols"]["BTC"]["candles"]["1"] = server.resample(
            server.BARS["BTC"], 1, server.TF_BARS[1] + 50)
        with patch.object(server, "STREAM", {"seq": 0, "payload": None}):
            server.emit_once(force=True)
            before = server.STREAM["payload"]["stateVersion"]
            last_ms = int(server.BARS["BTC"][-1, 0])
            server.BOOK.trade("BTC", last_ms + 60000, 3, 1)
            server.emit_once()
            event = server.STREAM["payload"]
        self.assertGreater(event["stateVersion"], before)
        self.assertIsNone(event["baseVersion"])
        self.assertEqual(len(server.STATE["symbols"]["BTC"]["candles"]["1"]), server.TF_BARS[1])

    def test_stream_does_not_send_saved_event_older_than_initial_tick(self):
        class FakeCondition:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def wait_for(self, predicate, timeout):
                return predicate()

        class FakeOutput:
            def __init__(self):
                self.lines = []

            def write(self, data):
                if data.startswith(b": keepalive"):
                    raise OSError("end test")
                self.lines.append(data)
                if len(self.lines) >= 3:
                    raise OSError("end test")

            def flush(self):
                pass

        handler = object.__new__(server.Handler)
        handler.wfile = FakeOutput()
        handler.send_response = lambda *args: None
        handler.send_header = lambda *args: None
        handler.end_headers = lambda: None
        with patch.object(server, "STREAM", {"seq": 7, "payload": {"markupRev": 3}}), \
             patch.object(server, "STREAM_CV", FakeCondition()):
            handler._stream()
        events = [json.loads(line[6:]) for line in handler.wfile.lines if line.startswith(b"data: ")]
        self.assertEqual([event["markupRev"] for event in events], [4])
        self.assertEqual(events[0]["stateVersion"], 7)
        self.assertIsNone(events[0]["baseVersion"])

    def test_latest_stream_event_recovers_both_symbols_after_skipped_event(self):
        server.BARS["ETH"] = bars()
        server.STATE["symbols"]["ETH"] = {"candles": {"5": [{"time": 1}]}}
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        with patch.object(server, "STREAM", {"seq": 0, "payload": None}):
            server.BOOK.dirty.add("BTC")
            server.emit_once()
            server.BOOK.dirty.add("ETH")
            server.emit_once()
            payload = server.STREAM["payload"]
        self.assertEqual(set(payload["last"]), {"BTC", "ETH"})
        self.assertEqual(payload["last"]["BTC"]["5"][-1]["close"], 2)
        self.assertEqual(payload["last"]["ETH"]["5"][-1]["close"], 2)

    def test_callback_is_installed_before_feed_threads_start(self):
        started = []

        class FakeFeed:
            def __init__(self, symbols, book, *args, **kwargs):
                self.book = book

            def run(self):
                pass

            def confirm_loop(self):
                pass

        class FakeThread:
            def __init__(self, *, target, daemon, name, args=()):
                self.name = name

            def start(self):
                self.assert_callback()
                started.append(self.name)

            @staticmethod
            def assert_callback():
                if server.BOOK.on_closed_update is None:
                    raise AssertionError("callback not installed")

        class FakeServer:
            def __init__(self, *args):
                pass

            def serve_forever(self):
                pass

        with patch.object(sys, "argv", ["dal_server.py", "--symbols", "BTC"]), \
             patch.object(server, "load_klines", return_value=bars()), \
             patch.object(server, "fetch_tick_size", return_value=0.01), \
             patch.object(server, "refresh_markup", return_value={"BTC": True}), \
             patch.object(server, "LiveFeed", FakeFeed), \
             patch.object(server.threading, "Thread", FakeThread), \
             patch.object(server, "QuietServer", FakeServer):
            self.assertEqual(server.main(), 0)
        self.assertIn("live", started)
        self.assertIn("confirm", started)
        self.assertEqual(server.BOOK.on_closed_update.__self__.retry_delay, 30)

    def test_history_correction_during_rebuild_is_not_lost(self):
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        server.BOOK.healed.add("BTC")
        original_resample = server.resample
        changed = []

        def resample(k, minutes, limit):
            self.assertFalse(server.LOCK.locked())
            if not changed:
                changed.append(True)
                correction = server.BARS["BTC"][10:11].copy()
                correction[0, 4] = 7
                correction[0, 2] = 7
                server.BOOK.confirm("BTC", correction, ws_closed=True)
            return original_resample(k, minutes, limit)

        with patch.object(server, "resample", side_effect=resample):
            server.emit_once()
        self.assertIn("BTC", server.BOOK.healed)
        self.assertEqual(server.STATE["markupRev"], 4)
        server.emit_once()
        self.assertNotIn("BTC", server.BOOK.healed)
        self.assertEqual(server.STATE["markupRev"], 5)
        corrected_bar = next(b for b in server.STATE["symbols"]["BTC"]["candles"]["5"]
                             if b["time"] == 600)
        self.assertEqual(corrected_bar["high"], 7)

    def test_failed_history_rebuild_is_retried(self):
        server.BOOK = MinuteBook(server.BARS, server.LOCK)
        server.BOOK.healed.add("BTC")
        with patch.object(server, "resample", side_effect=ValueError("broken")):
            with self.assertRaisesRegex(ValueError, "broken"):
                server.emit_once()
        self.assertIn("BTC", server.BOOK.healed)
        server.emit_once()
        self.assertNotIn("BTC", server.BOOK.healed)
        self.assertEqual(server.STATE["markupRev"], 5)


class SchedulerTests(unittest.TestCase):
    def start(self, scheduler):
        thread = threading.Thread(target=scheduler.run)
        thread.start()

        def cleanup():
            scheduler.stop()
            thread.join(2)
            self.assertFalse(thread.is_alive())

        self.addCleanup(cleanup)

    def test_duplicate_events_and_fairness_during_slow_work(self):
        calls = []
        entered = threading.Event()
        release = threading.Event()
        done = threading.Event()

        def calculate(sym):
            calls.append(sym)
            if len(calls) == 1:
                entered.set()
                self.assertTrue(release.wait(2))
            if len(calls) == 3:
                done.set()
            return True

        scheduler = MarkupScheduler(["BTC", "ETH"], calculate, 60)
        scheduler.notify("BTC")
        scheduler.notify("BTC")
        self.start(scheduler)
        self.assertTrue(entered.wait(2))
        scheduler.notify("ETH")
        for _ in range(10):
            scheduler.notify("BTC")
            scheduler.notify("ETH")
        release.set()
        self.assertTrue(done.wait(2))
        self.assertEqual(calls, ["BTC", "ETH", "BTC"])

    def test_failure_is_delayed_even_with_more_events_then_recovers(self):
        calls = []
        first = threading.Event()
        second = threading.Event()

        def calculate(sym):
            calls.append(sym)
            (first if len(calls) == 1 else second).set()
            return len(calls) > 1

        scheduler = MarkupScheduler(["BTC"], calculate, 60, retry_delay=0.2)
        scheduler.notify("BTC")
        self.start(scheduler)
        self.assertTrue(first.wait(2))
        for _ in range(20):
            scheduler.notify("BTC")
        self.assertFalse(second.wait(0.05))
        self.assertTrue(second.wait(2))
        self.assertEqual(calls, ["BTC", "BTC"])

    def test_long_timer_does_not_delay_retry_or_lose_events(self):
        clock = [100.0]
        version = [0]
        calls = []
        first = threading.Event()
        recovered = threading.Event()
        subsequent = threading.Event()

        def calculate(sym):
            calls.append((clock[0], version[0]))
            if len(calls) == 1:
                first.set()
                return False
            (recovered if len(calls) == 2 else subsequent).set()
            return True

        with patch.object(dal_scheduler.time, "monotonic", side_effect=lambda: clock[0]):
            scheduler = MarkupScheduler(["BTC"], calculate, period=300)
            scheduler.notify("BTC")
            thread = threading.Thread(target=scheduler.run)
            thread.start()
            try:
                self.assertTrue(first.wait(2))
                with scheduler._cv:
                    self.assertTrue(scheduler._cv.wait_for(
                        lambda: scheduler._pending.get("BTC") == 130, timeout=2))
                clock[0] = 129
                version[0] = 1
                for _ in range(10):
                    scheduler.notify("BTC")
                with scheduler._cv:
                    self.assertEqual(scheduler._pending["BTC"], 130)
                    clock[0] = 130
                    scheduler._cv.notify()
                self.assertTrue(recovered.wait(2))
                version[0] = 2
                scheduler.notify("BTC")
                self.assertTrue(subsequent.wait(2))
            finally:
                scheduler.stop()
                thread.join(2)
        self.assertFalse(thread.is_alive())
        self.assertEqual(calls, [(100, 0), (130, 1), (130, 2)])

    def test_slow_failure_does_not_block_other_symbols_after_timeout(self):
        entered = threading.Event()
        release = threading.Event()
        second = threading.Event()
        calls = []

        def calculate(sym):
            calls.append(sym)
            if sym == "BTC":
                entered.set()
                self.assertTrue(release.wait(2))
                raise TimeoutError("offline")
            second.set()
            return True

        scheduler = MarkupScheduler(["BTC", "ETH"], calculate, 60, retry_delay=0.2,
                                    log=lambda message: None)
        scheduler.notify("BTC")
        scheduler.notify("ETH")
        self.start(scheduler)
        self.assertTrue(entered.wait(2))
        self.assertFalse(second.is_set())
        release.set()
        self.assertTrue(second.wait(2))
        self.assertEqual(calls[:2], ["BTC", "ETH"])

    def test_timer_recovers_a_missed_event(self):
        calls = []
        done = threading.Event()

        def calculate(sym):
            calls.append(sym)
            if len(calls) == 2:
                done.set()
            return True

        scheduler = MarkupScheduler(["BTC", "ETH"], calculate, 0.1)
        self.start(scheduler)
        self.assertTrue(done.wait(2))
        self.assertEqual(calls[:2], ["BTC", "ETH"])


if __name__ == "__main__":
    unittest.main()
