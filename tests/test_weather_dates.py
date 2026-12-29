import json
import sqlite3
import unittest
from datetime import date
from unittest.mock import Mock, MagicMock

from travelmind.agent import Agent
from travelmind.dates import resolve_weather
from travelmind.providers.open_meteo import OpenMeteoProvider
from travelmind.storage import build


class CalendarTests(unittest.TestCase):
    def test_calendar_boundaries(self):
        for day, expected in [("2026-12-31","2027-01-01"), ("2028-02-28","2028-02-29")]:
            self.assertEqual(resolve_weather("Tomorrow?", "2024-06-01", date.fromisoformat(day)), expected)

    def test_mixed_request(self):
        for text in ("Today and tomorrow", "Hotel tomorrow, weather on 2027-01-01",
                     "Friday instead of tomorrow", "Not tomorrow"):
            self.assertEqual(resolve_weather(text, "2027-01-01", date(2026,12,28)), "2027-01-01")

    def test_day_after_tomorrow(self):
        self.assertEqual(resolve_weather("the day after tomorrow?", "2024-06-01",
                                         date(2026,12,28)), "2026-12-30")

    def replay(self, question):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        build(db)
        opener = MagicMock()
        payload = {"daily": {"time":["2026-12-29"], "temperature_2m_max":[13.6]}}
        opener.return_value.__enter__.return_value.read.return_value = json.dumps(payload).encode()
        weather = OpenMeteoProvider(db, opener=opener, clock=lambda: date(2026,12,28))
        fn = dict(name="get_weather", arguments=json.dumps(dict(city="Shiraz",date="2024-06-01")))
        model = Mock(side_effect=[dict(tool_calls=[dict(id="w",function=fn)]), dict(content="Reply")])
        agent = Agent(db, model, weather)
        answer = agent.reply(question)
        self.assertIn("2026-12-28", model.call_args.args[0][0]["content"])
        return agent.events[0], opener, answer

    def test_reported_failure(self):
        event, opener, answer = self.replay("What will the weather be like in Shiraz tomorrow?")
        self.assertIn("2024-06-01", event["model_arguments"])
        self.assertEqual(event["arguments"]["date"], "2026-12-29")
        self.assertIn("start_date=2026-12-29", opener.call_args.args[0].full_url)
        self.assertEqual(event["result"]["temperature_max_c"], 13.6)
        self.assertIn("Open-Meteo", answer)

    def test_explicit_past(self):
        event, opener, answer = self.replay("Weather in Shiraz on 2024-06-01?")
        self.assertEqual(event["result"]["source_type"], "unavailable")
        opener.assert_not_called()
        self.assertNotIn("Weather data by", answer)
