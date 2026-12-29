import unittest
from travelmind.weather_output import CREDIT, condition, render


class OutputTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(city="شیراز", date="2026-12-29", condition=condition(3),
                         temperature_max_c=13.6, temperature_min_c=3.3,
                         precipitation_probability_max_pct=15, wind_speed_max_kmh=11.8,
                         source_type="live_api")
        self.trace = [("get_weather", {}, self.data)]

    def test_cloud_cover(self):
        self.assertEqual(condition(2), "Partly cloudy")
        self.assertEqual(condition(3), "Overcast")
        self.assertIsNone(condition(None))
        self.assertIsNone(condition(1000))

    def test_wrong_description_and_duplicate(self):
        output = render("Partly cloudy. " + CREDIT + "\n" + CREDIT, self.trace)
        self.assertEqual(output.count(CREDIT), 1)
        self.assertNotIn("Partly cloudy", output)
        for word in ("Overcast", "13.6°C", "3.3°C", "15%", "11.8 km/h"):
            self.assertIn(word, output)

    def test_failed_weather(self):
        self.assertEqual(render("Outside range. " + CREDIT, [
            ("get_weather", {}, {"error":"unavailable"})]), "Outside range.")

    def test_advice(self):
        output = render("[ADVICE] Bring a jacket. " + CREDIT, self.trace)
        self.assertIn("Bring a jacket.", output)
        self.assertEqual(output.count(CREDIT), 1)

    def test_missing_and_zero(self):
        self.data.update(temperature_min_c=0, temperature_max_c=None)
        output = render("[FORECAST]", self.trace)
        self.assertIn("low 0°C", output)
        self.assertNotIn("None", output)

    def test_jacket_replay(self):
        advice = ("It would be wise to bring a jacket for sightseeing "
                  "to stay comfortable in the cooler temperatures.")
        body = ("The weather in Shiraz tomorrow is expected to be overcast with a "
                "maximum temperature around 13.6°C and a minimum around 3.3°C. " + advice)
        for tag in ("[ADVICE] ", ""):
            output = render(tag + body, self.trace)
            self.assertIn(advice, output)
            for term in ("13.6°C", "3.3°C", CREDIT, "Overcast"):
                self.assertEqual(output.lower().count(term.lower()), 1)

    def test_keep_combined_advice(self):
        sentence = "With a low of 3.3°C, bring a warm jacket."
        self.assertIn(sentence, render("[ADVICE] " + sentence, self.trace))

    def test_preserve_mixed_tools(self):
        trace = self.trace + [("search_hotels", {}, {})]
        self.assertIn("Sasan Hotel", render("Sasan Hotel costs 2,499,000 toman.", trace))

    def test_untagged_advice(self):
        self.assertIn("Bring a jacket.", render("Bring a jacket.", self.trace))
