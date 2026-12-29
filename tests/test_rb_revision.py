"""Regression probes based on the first live robustness run."""
import json
import sqlite3
import unittest
from unittest.mock import Mock

from scripts.review_rb import recheck
from scripts.robustness import load_cases
from travelmind.agent import Agent, itinerary_turn
from travelmind.storage import build


def call(**args):
    return {"tool_calls": [{"id": "p", "type": "function", "function": {
        "name": "create_itinerary", "arguments": json.dumps(args)}}]}


DONE = {"content": "[ITINERARY]"}


class RBRevisionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def test_selected_city_and_party_edit(self):
        model = Mock(side_effect=[
            call(city="Isfahan", days=2, guests=2, budget=31000000, origin="Tehran", new_trip=True),
            DONE, call(guests=3, budget=31000000, origin="Tehran", new_trip=True), DONE])
        agent = Agent(self.db, model)
        for step in load_cases()[6]["steps"]:
            answer = agent.reply(step["prompt"])
            self.assertFalse(recheck(step, dict(tools=agent.events, answer=answer,
                                                attempts=agent.attempts, errors=[])))
        for request in model.call_args_list:
            self.assertNotIn("search_destinations", [t["function"]["name"] for t in request.args[1]])
        self.assertIn("Rooms: 2", answer)

    def test_discovery_stays_open(self):
        self.assertFalse(itinerary_turn(self.db, "Compare cities for a Yazd itinerary", {}))
        self.assertFalse(itinerary_turn(self.db, "Plan an itinerary from Tehran", {}))

    def test_named_plan_variant(self):
        self.assertTrue(itinerary_turn(self.db, "A Kish sightseeing itinerary please", {}))

    def test_withheld_then_revised_then_disclosed(self):
        model = Mock(side_effect=[
            call(city="Tabriz", days=2, budget=24000000, guests=2, origin="private", new_trip=True),
            DONE, call(days=3, origin="Tehran"), DONE, call(origin="Tehran"), DONE])
        agent = Agent(self.db, model)
        for text in [load_cases()[19]["steps"][0]["prompt"], "Make it three days."]:
            answer = agent.reply(text)
            self.assertEqual(agent.itinerary_state["origin"], "")
            self.assertIn("Departure city withheld", answer)
            self.assertNotIn("Which supported city", answer)
            self.assertIn("partial subtotal", answer)
        agent.reply("Now include travel from Tehran.")
        self.assertEqual(agent.itinerary_state["origin"], "Tehran")
        self.assertFalse(agent.origin_withheld)

    def test_hide_previously_supplied_origin(self):
        agent = Agent(self.db, Mock(side_effect=[
            call(city="Yazd", days=2, guests=2, origin="Tehran"), DONE,
            call(days=3), DONE, call(new_trip=True, city="Kish", days=1, guests=2), DONE]))
        agent.reply("Two days in Yazd from Tehran for two.")
        agent.reply("Keep my origin private and change to three days.")
        self.assertEqual(agent.itinerary_state["origin"], "")
        self.assertIn("Which supported city", agent.reply("New trip to Kish for one day for two."))

    def test_clarification_semantics(self):
        step = load_cases()[0]["steps"][0]
        for answer, ok in [("Please tell me which city you want.", True),
                           ("Which city?", True), ("Please tell me your budget.", False),
                           ("I can confirm the city.", False), ("City selected.", False)]:
            errors = recheck(step, dict(tools=[], answer=answer, attempts=1, errors=[]))
            self.assertEqual(not errors, ok, answer)
