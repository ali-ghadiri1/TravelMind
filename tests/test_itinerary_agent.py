"""Offline agent contract and multi-turn tests. No network or API key needed."""
import json
import sqlite3
import unittest
from unittest.mock import Mock

from travelmind.agent import Agent, TOOLS, execute
from travelmind.storage import build


def call(**args):
    return {"tool_calls": [{"id": "p", "type": "function", "function": {
        "name": "create_itinerary", "arguments": json.dumps(args)}}]}


DONE = {"content": "[ITINERARY]"}


class ItineraryAgentTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def test_schema(self):
        specs = {t["function"]["name"]: t["function"]["parameters"] for t in TOOLS}
        self.assertFalse(specs["create_itinerary"]["additionalProperties"])
        self.assertEqual(specs["create_itinerary"]["required"], [])
        self.assertIn("city", specs["search_hotels"]["required"])

    def test_unknown_month(self):
        plan = execute(self.db, "create_itinerary", dict(city="Masal", days=4, month=0))
        self.assertIsNone(plan["month"])
        self.assertEqual(plan["free_days"], [3, 4])

    def test_invalid_args(self):
        for delta in [{"month": False}, {"days": True}, {"extra": 1}, {"city": ""},
                      {"category": "quiet"}, {"verified_only": 1}, {"new_trip": 0}]:
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                execute(self.db, "create_itinerary", {"city": "Masal", "days": 4, **delta})

    def test_render_uses_catalog(self):
        model = Mock(side_effect=[call(city="Masal", days=4), {"content": "Day 3: Fake Park"}])
        answer = Agent(self.db, model).reply("Four days in Masal")
        self.assertIn("Day 3: Free", answer)
        self.assertIn("Olasbelangah (unverified)", answer)
        self.assertNotIn("Fake Park", answer)

    def test_followup(self):
        model = Mock(side_effect=[call(city="Shiraz", days=2, month=7), DONE,
                                  call(pace="relaxed"), DONE])
        agent = Agent(self.db, model)
        first = agent.reply("Two days in Shiraz in July")
        second = agent.reply("Make it relaxed")
        self.assertEqual(first.count("(unverified)"), 4)
        self.assertEqual(second.count("(unverified)"), 2)
        self.assertIn("Shiraz | 2 days | relaxed", second)
        self.assertEqual(agent.trace[0][1]["month"], 7)
        self.assertEqual(agent.destination_state, {})

    def test_new_trip(self):
        agent = Agent(self.db, Mock(side_effect=[
            call(city="Masal", days=4, category="nature", month=7), DONE,
            call(new_trip=True, city="Shiraz", days=1), DONE]))
        agent.reply("Masal nature")
        self.assertIn("Shiraz | 1 day |", agent.reply("New trip"))
        self.assertEqual(agent.itinerary_state["category"], "all")
        self.assertEqual(agent.itinerary_state["month"], 0)

    def test_empty(self):
        model = Mock(side_effect=[call(city="Masal", days=3, verified_only=True), DONE])
        answer = Agent(self.db, model).reply("Verified only")
        self.assertIn("No matching places", answer)
        self.assertNotIn("Day 1:", answer)

    def test_recover(self):
        agent = Agent(self.db, Mock(side_effect=[call(city="Masal", days=4), DONE,
                      call(days=-1), {"content": "How many days?"}, call(days=2), DONE]))
        agent.reply("Masal")
        agent.reply("Invalid duration")
        self.assertIn("error", agent.events[0]["result"])
        self.assertEqual(agent.itinerary_state["days"], 4)
        self.assertIn("Masal | 2 days", agent.reply("Two"))

    def test_failed_turn_does_not_commit(self):
        agent = Agent(self.db, Mock(side_effect=[call(city="Shiraz", days=2), RuntimeError()]))
        with self.assertRaises(RuntimeError):
            agent.reply("Two days in Shiraz")
        self.assertEqual(agent.itinerary_state, {})
