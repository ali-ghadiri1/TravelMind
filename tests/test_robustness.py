"""RB evaluation integrity and English forecast regression checks."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import robustness as rb
from travelmind.weather_output import summary


class RobustnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = rb.load_cases()

    def test_inventory(self):
        prompts = [s["prompt"] for c in self.cases for s in c["steps"]]
        self.assertEqual(len(prompts), 40)
        self.assertEqual(len(set(prompts)), 40)
        for file in ("generalization.json", "scenarios.json"):
            old = json.loads((rb.ROOT / "evals" / file).read_text(encoding="utf-8"))
            self.assertTrue(set(prompts).isdisjoint(s["prompt"] for c in old for s in c["steps"]))

    def test_offline_integration(self):
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            rb.preflight(self.cases)

    def test_all_catalog_cities(self):
        with (rb.ROOT / "data/cities.csv").open(encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                line = summary(dict(city=row["name"], date="2026-12-29"))
                self.assertTrue(line.startswith(row["slug"].title() + " forecast"), line)

    def test_unknown_city_preserved(self):
        self.assertTrue(summary(dict(city="New City", date="2026-12-29")).startswith("New City "))

    def test_local_clarification(self):
        for i in (1, 2):
            client = Mock(side_effect=AssertionError("unexpected paid call"))
            row = rb.run_case(self.cases[i], client)
            self.assertTrue(row["passed"])
            self.assertEqual(row["turns"][0]["attempts"], 0)

    def test_live_does_not_receive_labels(self):
        client = Mock(return_value={"content": "Which city?"})
        self.assertTrue(rb.run_case(self.cases[0], client)["passed"])
        messages, tools = client.call_args.args
        self.assertEqual(messages[-1]["content"], self.cases[0]["steps"][0]["prompt"])
        self.assertNotIn(self.cases[0]["expected"], json.dumps([messages, tools]))

    def test_bad_clarification_fails(self):
        client = Mock(return_value={"content": "Here is your itinerary."})
        self.assertFalse(rb.run_case(self.cases[0], client)["passed"])

    def test_failure_grounding(self):
        for answer, expected in [("Forecast unavailable.", True),
                                 ("Forecast unavailable, but rain is 90%.", False)]:
            client = Mock(side_effect=[{"tool_calls": [{"id": "a", "type": "function",
                "function": {"name": "get_weather", "arguments": json.dumps(
                    {"city": "Tabriz", "date": "2026-12-29"})}}]}, {"content": answer}])
            self.assertEqual(rb.run_case(self.cases[20], client)["passed"], expected)

    def test_missing_call_fails_even_during_outage(self):
        client = Mock(return_value={"content": "Forecast unavailable."})
        self.assertFalse(rb.run_case(self.cases[20], client)["passed"])

    def test_partial_forecast(self):
        turn = rb.run_case(self.cases[24])["turns"][0]
        self.assertEqual(turn["answer"].count("High "), 1)
        self.assertIn("incomplete", turn["answer"])

    @patch("builtins.print")
    def test_resume_and_changed_config(self, _print):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "short.json"
            client = Mock(model="stub", return_value={"content": "Which city?"})
            rb.live(self.cases[:1], client, "dummy-key", path)
            rb.live(self.cases[:1], client, "dummy-key", path)
            self.assertEqual(client.call_count, 1)
            self.assertTrue(path.with_suffix(".md").exists())
            client.model = "changed"
            with self.assertRaises(ValueError):
                rb.live(self.cases[:1], client, "dummy-key", path)
