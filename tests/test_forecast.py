import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend/src"))
import api
import h_forecast as job
from storage import Local


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.db = Local(":memory:")
        self.addCleanup(self.db.db.close)
        self.day = job.tomorrow()
        self.data = {"daily": {"time": ["today", self.day], "temperature_2m_min": [90, 3]},
                     "daily_units": {"temperature_2m_min": "°C"}}

    def test_districts(self):
        records = json.loads((ROOT / "data/ledger.json").read_text(encoding="utf-8"))
        names = {r["district"].split(" (")[0] for r in records}
        self.assertEqual(names, set(job.PLACES))
        self.assertEqual(len(names), 15)

    def test_edges(self):
        for name, cold, wave in [("Gaya", 10, 4), ("Srinagar", 5, 0), ("Uttarkashi", 5, 0)]:
            self.assertEqual(job.tier(name, cold + .1), "above")
            self.assertEqual(job.tier(name, cold), "cold")
            self.assertEqual(job.tier(name, wave + .1), "cold")
            self.assertEqual(job.tier(name, wave), "very_cold")

    def test_tomorrow(self):
        self.assertEqual(job.parse_low(self.data, self.day), 3)

    def test_wrong_date(self):
        with self.assertRaises(ValueError):
            job.parse_low(self.data, "yesterday")

    def test_after_midnight(self):
        # Open-Meteo can still list yesterday first, which pushes the wanted day to third place.
        self.data["daily"] = {"time": ["yesterday", "today", self.day], "temperature_2m_min": [90, 80, 3]}
        self.assertEqual(job.parse_low(self.data, self.day), 3)

    def test_quiet_run_keeps_good_reading(self):
        good = dict(job.unavailable("Gaya", self.day), status="ok", low_c=3, tier="cold")
        self.db.put(good)
        with patch("h_forecast.connect", return_value=self.db), patch.object(self.db, "close"), \
                patch("h_forecast.urlopen", side_effect=TimeoutError), patch("h_forecast.alert_states") as alert:
            job.handler({"quiet": True}, None)
        alert.assert_not_called()
        self.assertEqual(next(r for r in self.db.all() if r["id"] == "fc#Gaya")["low_c"], 3)

    def test_old_grid_hidden(self):
        old = dict(job.GRID, id="grid", target_date="yesterday", lows=[1])
        self.assertIsNone(job.tonight([old])["grid"])
        self.assertEqual(job.tonight([dict(old, target_date=self.day)])["grid"]["lows"], [1])

    def test_missing_or_invalid(self):
        for value in (None, False, float("nan"), "3"):
            self.data["daily"]["temperature_2m_min"][1] = value
            with self.assertRaises(ValueError):
                job.parse_low(self.data, self.day)

    @patch("h_forecast.urlopen", side_effect=TimeoutError)
    @patch("alerts.publish")
    def test_failure(self, publish, urlopen):
        row = job.fetch("Gaya", self.day)
        self.assertEqual(row["status"], "unavailable")
        self.assertIsNone(row["low_c"])
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 5)
        job.alert_states(self.db, [row], self.day)
        publish.assert_not_called()

    def test_stale_hidden_and_no_forecast_in_ledger(self):
        self.db.put(dict(job.unavailable("Gaya", "yesterday"), low_c=1, status="ok"))
        self.db.put(dict(id="r", status="reviewed"))
        self.db.put(dict(id="c", status="candidate"))
        with patch("api.connect", return_value=self.db), patch.object(self.db, "close"):
            self.assertEqual(len(json.loads(api.route("GET","/ledger",{}, {})["body"])), 1)
            night = json.loads(api.route("GET","/tonight",{}, {})["body"])
        self.assertTrue(all(r["low_c"] is None for r in night["forecasts"]))
        self.assertEqual(night["pending"], 1)

    @patch("alerts.publish")
    def test_one_per_state_per_night(self, publish):
        rows = [dict(job.unavailable(name, self.day), low_c=1, tier="cold", status="ok")
                for name in ["Gaya", "Saran", "Una"]]
        self.assertEqual(job.alert_states(self.db, rows, self.day), 2)
        self.assertEqual(job.alert_states(self.db, rows, self.day), 0)
        self.assertEqual(publish.call_count, 2)
        self.assertIn("Saran", publish.call_args_list[0].args[2])
        self.assertIn("Gaya", publish.call_args_list[0].args[2])

    @patch("alerts.publish")
    def test_retry_after_sns_error(self, publish):
        rows = [dict(job.unavailable("Gaya", self.day), low_c=2, tier="cold", status="ok")]
        publish.side_effect = OSError
        with self.assertRaises(OSError):
            job.alert_states(self.db, rows, self.day)
        publish.side_effect = None
        self.assertEqual(job.alert_states(self.db, rows, self.day), 1)
