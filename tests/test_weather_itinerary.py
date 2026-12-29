"""Offline forecast integration using fixed dates and synthetic provider replies."""
import json
import sqlite3
import unittest
from datetime import date
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit

from travelmind.agent import Agent, execute, plan_arguments, render_plan
from travelmind.providers.open_meteo import OpenMeteoProvider
from travelmind.services.weather_itinerary import penalty
from travelmind.storage import build
from travelmind.weather_output import CREDIT

DATES = ["2026-12-30", "2026-12-31", "2027-01-01"]
ARGS = dict(city="Shiraz", days=3, pace="packed", start_date=DATES[0], weather_aware=True)


class Response:
    def __init__(self):
        self.daily = dict(time=DATES, precipitation_probability_max=[0, 95, 10],
                          temperature_2m_max=[20, 20, 20])

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps({"daily": self.daily}).encode()


class WeatherItineraryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)
        self.response = Response()
        self.open = Mock(return_value=self.response)
        self.provider = OpenMeteoProvider(self.db, self.open, lambda: date(2026, 12, 29))

    def plan(self, **kw):
        return execute(self.db, "create_itinerary", {**ARGS, **kw}, self.provider)

    def test_group_integrity(self):
        old = self.plan(weather_aware=False)
        new = self.plan()
        self.assertTrue(new["weather_summary"]["reordered"])
        self.assertEqual(new["routing"], old["routing"])
        self.assertEqual([d["date"] for d in new["days"]], DATES)
        self.assertEqual([d["stops"] for d in new["days"]],
                         [old["days"][i]["stops"] for i in (1, 0, 2)])
        self.assertEqual(new["days"][1]["weather"]["precipitation_probability_max_pct"], 95)

    def test_one_request_and_cache(self):
        self.plan()
        query = parse_qs(urlsplit(self.open.call_args.args[0].full_url).query)
        self.assertEqual(query["start_date"], DATES[:1])
        self.assertEqual(query["end_date"], DATES[-1:])
        self.assertEqual(self.plan()["days"][0]["weather"]["cache"], "hit")
        self.assertEqual(self.provider.forecast("شیراز", DATES[0])["cache"], "hit")
        self.open.assert_called_once()

    def test_disabled(self):
        self.assertNotIn("weather_summary", self.plan(weather_aware=False))
        self.open.assert_not_called()

    def test_partial(self):
        self.response.daily["temperature_2m_max"][1] = None
        new = self.plan()
        self.assertEqual(new["weather_summary"]["usable_days"], 2)
        self.assertEqual(new["days"][1], self.plan(weather_aware=False)["days"][1])
        self.assertIn("incomplete", render_plan(new))

    def test_outage(self):
        self.open.side_effect = TimeoutError()
        result = self.plan()
        self.assertEqual(result["days"], self.plan(weather_aware=False)["days"])
        self.assertFalse(result["weather_summary"]["usable_days"])

    def test_outside_window(self):
        for start in ("2027-03-01", "2025-01-01"):
            self.assertEqual(self.plan(start_date=start)["weather_summary"]["usable_days"], 0)
        self.open.assert_not_called()

    def test_free_days(self):
        result = self.plan(city="Masal", days=4)
        self.assertEqual(result["free_days"], [3, 4])
        self.assertFalse(result["days"][2]["stops"])
        self.assertNotIn("weather", result["days"][2])

    def test_bad_arguments(self):
        for options in (dict(start_date=""), dict(start_date="2027-02-29"), dict(weather_aware=1)):
            with self.assertRaises(ValueError):
                self.plan(**options)
        self.open.assert_not_called()

    def test_temperature_and_invalid_data(self):
        def score(t, p):
            return penalty(dict(temperature_max_c=t, precipitation_probability_max_pct=p))
        self.assertGreater(score(36, 0), score(22, 0))
        self.assertGreater(score(4, 0), score(22, 0))
        self.assertEqual(score(20, 0), 0)
        for p in (True, None, -1, 101, float("nan")):
            self.assertIsNone(score(22, p))

    def test_state(self):
        initial = plan_arguments({}, ARGS)
        self.assertEqual(initial["month"], 12)
        changed = plan_arguments(initial, {"pace": "relaxed"})
        self.assertEqual(changed["start_date"], DATES[0])
        self.assertTrue(changed["weather_aware"])
        self.assertFalse(plan_arguments(changed, {"month": 7})["weather_aware"])
        self.assertFalse(plan_arguments(changed, {"start_date": ""})["weather_aware"])

    def test_relative_date_and_credit(self):
        msg = {"tool_calls": [{"id": "p", "type": "function", "function": {
            "name": "create_itinerary", "arguments": json.dumps(dict(ARGS, start_date="tomorrow"))}}]}
        client = Mock(side_effect=[msg, {"content": "[ITINERARY]"}])
        agent = Agent(self.db, client, self.provider)
        answer = agent.reply("Plan three days starting tomorrow based on weather.")
        self.assertEqual(answer.count(CREDIT), 1)
        self.assertIn("Day 1 (2026-12-30)", answer)
        self.assertIn("Outdoor-heavy", answer)
        self.assertEqual(agent.itinerary_state["start_date"], DATES[0])
