import json
import sqlite3
import unittest
from datetime import date
from unittest.mock import Mock
from travelmind.storage import build
from travelmind.providers.open_meteo import OpenMeteoProvider, WeatherUnavailable, ATTRIBUTION
from travelmind.agent import execute


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self):
        return json.dumps(self.payload).encode()


class OpenMeteoTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)
        self.opener = Mock(return_value=FakeResponse({
            "daily": {
                "time": ["2026-12-29"],
                "weather_code": [3],
                "temperature_2m_max": [14.2],
                "temperature_2m_min": [5.1],
                "precipitation_probability_max": [20],
                "wind_speed_10m_max": [11.4],
            }
        }))
        self.provider = OpenMeteoProvider(self.db, opener=self.opener,
                                          clock=lambda: date(2026, 12, 28))

    def test_forecast_shape_and_attribution(self):
        result = self.provider.forecast("شیراز", "2026-12-29")
        self.assertEqual(result["source_type"], "live_api")
        self.assertEqual(result["temperature_max_c"], 14.2)
        self.assertEqual(result["attribution"], ATTRIBUTION)
        self.assertEqual(result["cache"], "miss")

    def test_cache_avoids_second_http_call(self):
        self.provider.forecast("شیراز", "2026-12-29")
        cached = self.provider.forecast("شیراز", "2026-12-29")
        self.assertEqual(cached["cache"], "hit")
        self.assertEqual(self.opener.call_count, 1)

    def test_past_date_rejected(self):
        with self.assertRaises(WeatherUnavailable):
            self.provider.forecast("شیراز", "2026-12-27")

    def test_date_beyond_forecast_window_rejected(self):
        with self.assertRaises(WeatherUnavailable):
            self.provider.forecast("شیراز", "2027-01-20")

    def test_unknown_city_rejected(self):
        with self.assertRaises(WeatherUnavailable):
            self.provider.forecast("Unknown City", "2026-12-29")

    def test_agent_weather_tool(self):
        result = execute(self.db, "get_weather", {"city": "Shiraz", "date": "2026-12-29"}, self.provider)
        self.assertEqual(result["provider"], "Open-Meteo")


if __name__ == "__main__":
    unittest.main()
