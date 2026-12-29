"""Behavioral tests for user intent, repeated reads and state resets."""
import json
import sqlite3
import unittest
from unittest.mock import Mock, patch
from travelmind.agent import Agent, recommend
from travelmind.storage import build
from travelmind.turn_policy import clarification


def batch(name, *args):
    return {"tool_calls": [{"id":str(i),"type":"function",
            "function":{"name":name,"arguments":json.dumps(a)}} for i,a in enumerate(args)]}


DONE = {"content": "Done"}
QUERY = dict(guests=2,days=3,budget=26000000,origin="Tehran",month=5,interests=["quiet"])


class TurnPolicyTests(unittest.TestCase):
    def setUp(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        build(db)
        self.model = Mock()
        self.agent = Agent(db, self.model)

    def test_group_budget(self):
        text = "Our whole holiday costs 25 million toman. Which hotel can we get?"
        self.assertIn("per night", self.agent.reply(text))
        self.model.assert_not_called()
        self.assertEqual(self.agent.events, [])

    def test_missing_day(self):
        answer = self.agent.reply("Plan around rain in August. We haven't picked a start date.")
        self.assertIn("start date", answer)
        self.model.assert_not_called()

    def test_separate_room_cap(self):
        self.assertIsNone(clarification("Whole trip 30 million. Hotel up to 2 million per night."))

    def test_dated_forecast(self):
        self.assertIsNone(clarification("Plan around weather starting 2027-01-03."))

    def test_state_after_cost_opt_out(self):
        self.model.side_effect = [
            batch("create_itinerary",dict(city="Tabriz",days=3,budget=19000000,guests=3)),DONE,
            batch("create_itinerary",dict(city="Rasht",days=2,guests=3,new_trip=True)),DONE]
        self.agent.reply("Plan three days in Tabriz for three")
        answer = self.agent.reply("New itinerary in Rasht for two days. Skip the costs.")
        self.assertNotIn("Group estimate", answer)
        self.assertEqual(self.agent.itinerary_state["guests"],0)
        self.assertEqual(json.loads(self.agent.events[0]["model_arguments"])["guests"],3)

    def test_repeated_search(self):
        self.model.side_effect = [batch("search_destinations",QUERY,dict(reversed(list(QUERY.items())))), DONE]
        with patch("travelmind.agent.recommend", wraps=recommend) as service:
            answer = self.agent.reply("Suggest destinations")
            service.assert_called_once()
        self.assertEqual(answer.count("Group estimates"), 1)
        self.assertEqual(len(self.agent.trace),1)
        self.assertTrue(self.agent.events[1]["reused"])
        self.assertEqual(len([m for m in self.agent.turns[0] if m["role"]=="tool"]),2)

    def test_different_searches(self):
        self.model.side_effect = [batch("search_destinations", QUERY, dict(QUERY,guests=4)), DONE]
        self.agent.reply("Compare destinations")
        self.assertEqual(len(self.agent.trace),2)

    def test_empty_simulation(self):
        self.model.side_effect = [batch("search_hotels",dict(city="Masal",guests=2,budget=1,
            arrival="2027-02-01",breakfast=True)),{"content":"Sold out."}]
        answer = self.agent.reply("Find hotels")
        self.assertNotIn("Sold out",answer)
        self.assertIn("Live availability is unknown",answer)
