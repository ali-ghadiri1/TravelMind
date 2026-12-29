"""Regression cases for tool choice and normalized itinerary arguments."""
import json
import sqlite3
import unittest
from unittest.mock import Mock

from travelmind.agent import Agent, itinerary_turn
from travelmind.storage import build


def call(**args):
    return {"tool_calls": [{"id": "p", "type": "function", "function": {
        "name": "create_itinerary", "arguments": json.dumps(args)}}]}


DONE = {"content": "[ITINERARY]"}


class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def test_selected_destination(self):
        self.assertTrue(itinerary_turn(self.db, "Plan four days in Yazd from Tehran.", {}))

    def test_discovery_available(self):
        for text in ("Compare destinations for three days", "Where can we go on our budget?",
                     "Suggest another city for two days"):
            self.assertFalse(itinerary_turn(self.db, text, {"city": "shiraz"}))

    def test_budget_and_acceptance(self):
        model = Mock(side_effect=[
            call(city="Shiraz", days=3, guests=2, origin="Tehran", budget=30000000), DONE,
            call(budget=15000000), DONE,
            call(city="Kashan", days=2, new_trip=True), DONE])
        agent = Agent(self.db, model)
        agent.reply("Plan three days in Shiraz from Tehran.")
        answer = agent.reply("Lower the budget to 15 million. Suggest an alternative.")
        self.assertIn("4,726,300", answer)
        self.assertEqual(agent.itinerary_state["days"], 3)
        self.assertIn("773,700", agent.reply("Use the two-day version."))
        self.assertEqual(agent.itinerary_state["city"], "shiraz")
        self.assertIn("Kashan", agent.events[0]["model_arguments"])
        for request in model.call_args_list:
            self.assertNotIn("search_destinations", [t["function"]["name"] for t in request.args[1]])

    def test_month_only_then_reset(self):
        model = Mock(side_effect=[
            call(city="Shiraz", days=2, month=7, pace="relaxed", weather_aware=True, new_trip=True),
            DONE, call(city="Masal", days=4, new_trip=True), DONE])
        provider = Mock()
        agent = Agent(self.db, model, provider)
        agent.reply("Plan two relaxed days in Shiraz in July.")
        self.assertEqual(agent.itinerary_state["month"], 7)
        self.assertFalse(agent.itinerary_state["weather_aware"])
        provider.forecast_many.assert_not_called()
        agent.reply("Start a fresh four-day trip to Masal.")
        self.assertEqual(agent.itinerary_state["month"], 0)
        self.assertEqual(agent.itinerary_state["pace"], "balanced")

    def test_explicit_undated_weather_still_requires_date(self):
        agent = Agent(self.db, Mock(side_effect=[call(city="Yazd", days=2, weather_aware=True),
                                                {"content": "What date?"}]))
        agent.reply("Plan two weather-aware days in Yazd.")
        self.assertIn("error", agent.events[0]["result"])
        self.assertFalse(agent.itinerary_state)

    def test_named_change_allowed(self):
        agent = Agent(self.db, Mock(side_effect=[call(city="Shiraz", days=3), DONE,
                                                call(city="Kashan", days=2), DONE]))
        agent.reply("Plan three days in Shiraz.")
        agent.reply("Switch to Kashan for two days.")
        self.assertEqual(agent.itinerary_state["city"], "kashan")
