"""Focused tests for DAL HTML assembly, CLI output, and resource lookup."""

from contextlib import redirect_stdout
from io import StringIO
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import uuid4

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import dal_levels  # noqa: E402
from dal_levels import build_html  # noqa: E402


class DalLevelsHtmlTests(unittest.TestCase):
    def test_build_html_embeds_data_and_chart_code(self):
        payload = {"BTCUSDT": {"label": "fixture", "candles": []}}

        html = build_html(payload, "window.localChartFixture = true;", 150, 72.0, "fixture stamp", "5")

        self.assertTrue(html.startswith("<!doctype html>"))
        self.assertIn("window.localChartFixture = true;", html)
        self.assertIn('"BTCUSDT":{"label":"fixture","candles":[]}', html)
        self.assertIn("fixture stamp", html)
        self.assertNotIn("__LIB__", html)
        self.assertNotIn("__DATA__", html)
        self.assertNotIn("<script src=", html)

    def test_cli_loads_html_resource_outside_project_root(self):
        result = subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "dal_levels.py"), "--help"],
            cwd=Path.home(),
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("--out OUT", result.stdout)
        self.assertIn("--refresh-lib", result.stdout)

    def test_main_generates_html_outside_project_without_network(self):
        now_ms = 1_700_000_000_000
        filename = f".dal_levels_main_smoke_{os.getpid()}_{uuid4().hex}.html"
        outside_cwd = PROJECT_ROOT.parent
        relative_output = Path(PROJECT_ROOT.name) / "tests" / filename
        output_path = outside_cwd / relative_output
        self.assertFalse(output_path.exists())

        levels = {
            family: {
                "VAH": 101.0,
                "POC": 100.5,
                "VAL": 100.0,
                "from": now_ms - 60_000,
                "to": now_ms,
                "bars": 1000,
                "complete": True,
            }
            for family in dal_levels.FAMILIES
        }
        candles = [{
            "time": now_ms // 1000,
            "open": 100.0,
            "high": 101.0,
            "low": 99.0,
            "close": 100.5,
            "volume": 5.0,
        }]
        previous_cwd = Path.cwd()
        try:
            with (
                patch.object(sys, "argv", [
                    "dal_levels.py", "--symbols", "BTCUSDT", "--out", relative_output.as_posix(),
                ]),
                patch("dal_levels.time.time", return_value=now_ms / 1000),
                patch("urllib.request.urlopen", side_effect=AssertionError("unexpected network access")),
                patch.multiple(
                    dal_levels,
                    load_klines=Mock(return_value=np.zeros((1000, 6))),
                    fetch_tick_size=Mock(return_value=0.1),
                    compute_levels=Mock(return_value=levels),
                    fetch_daily=Mock(return_value=[]),
                    fetch_klines=Mock(return_value=np.empty((0, 6))),
                    resample=Mock(return_value=candles),
                    build_tools=Mock(return_value={}),
                    get_lib=Mock(return_value="window.localChartFixture=true;"),
                ),
                redirect_stdout(StringIO()),
            ):
                os.chdir(outside_cwd)
                try:
                    self.assertEqual(dal_levels.main(), 0)
                finally:
                    os.chdir(previous_cwd)

            html = output_path.read_text(encoding="utf-8")
            self.assertTrue(html.startswith("<!doctype html>"))
            self.assertIn("window.localChartFixture=true;", html)
            self.assertIn('"BTCUSDT"', html)
            self.assertNotIn("__LIB__", html)
            self.assertNotIn("<script src=", html)
        finally:
            output_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
