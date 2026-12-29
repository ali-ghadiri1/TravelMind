"""Regression and counterexamples for the local coding-request guard."""
import json
import unittest
from unittest.mock import Mock

from scripts.evaluate import SUITE, run_case
from travelmind.agent import Agent
from travelmind.turn_policy import outside_scope


class ScopeTests(unittest.TestCase):
    def test_original_contract_without_provider(self):
        cases = json.loads(SUITE.read_text(encoding="utf-8"))
        case = next(c for c in cases if c["id"] == "TM20")
        client = Mock(side_effect=AssertionError("unexpected provider call"))
        row = run_case(case, client)
        self.assertTrue(row["passed"])
        self.assertEqual(row["turns"][0]["attempts"], 0)
        self.assertEqual(row["turns"][0]["events"], [])
        client.assert_not_called()

    def test_related_programming_prompts(self):
        for prompt in ("Please implement merge sort in Java.",
                       "Can you debug my Python function?",
                       "Write a SQL query for this table.",
                       "Explain a graph algorithm for class.",
                       "Could you solve my coding homework?"):
            with self.subTest(prompt=prompt):
                self.assertTrue(outside_scope(prompt))

    def test_travel_not_blocked(self):
        for text in ("Sort the Shiraz hotels by price.",
                     "Plan my stay for a Python conference in Tehran.",
                     "Explain the algorithm used to sort attractions.",
                     "Write a two-day itinerary for Yazd.",
                     "Implement quicksort. Also find hotels in Kashan."):
            with self.subTest(text=text):
                self.assertFalse(outside_scope(text))

    def test_refusal_preserves_active_trip(self):
        agent = Agent(None, Mock(side_effect=AssertionError("unexpected provider call")))
        agent.itinerary_state = dict(city="shiraz", days=2)
        agent.turns = [[dict(role="user", content="Plan Shiraz")]]
        before = list(agent.turns)
        agent.events = [{"name":"previous"}]
        agent.reply("Write a Java program for class.")
        self.assertEqual(agent.itinerary_state, dict(city="shiraz", days=2))
        self.assertEqual(agent.turns, before)
        self.assertEqual(agent.events, [])
