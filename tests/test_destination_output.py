"""Regression tests for the monetary presentation layer and offline audit."""
import json
import sqlite3
import unittest
from unittest.mock import Mock

from scripts.audit_costs import audit
from travelmind.agent import Agent, execute
from travelmind.services.destination_output import money, shortlist
from travelmind.storage import build

ARGS = dict(guests=2, days=4, budget=30_000_000, origin="Tehran", month=7,
            interests=["nature", "quiet"])


def call(name, args):
    return {"id": name, "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}


class DestinationOutputTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def simulate(self, args, extra=()):
        calls = [call("search_destinations", args), *extra]
        client = Mock(side_effect=[{"tool_calls": calls}, {"content": "Masal: 17.3 million. All fit!"}])
        agent = Agent(self.db, client)
        answer = agent.reply("Which destinations do you suggest?")
        self.assertNotIn("17.3 million", answer)
        self.assertNotIn("All fit!", answer)
        self.assertEqual(agent.turns[-1][-1]["content"], answer)
        return dict(answer=answer, events=agent.events)

    def test_exact_totals(self):
        answer = self.simulate(ARGS)["answer"]
        for amount in (17_344_800, 18_594_400, 17_724_300, 19_364_400, 25_226_300):
            self.assertIn(f"{amount:,} toman", answer)

    def test_missing_origin(self):
        answer = self.simulate(dict(ARGS, origin=""))["answer"]
        self.assertIn("Partial estimate: 13,200,000 toman", answer)
        self.assertIn("affordability are unknown", answer)
        self.assertNotIn("Within budget", answer)

    def test_unknown_month_with_origin(self):
        answer = self.simulate(dict(ARGS, month=0))["answer"]
        self.assertIn("17,344,800 toman", answer)
        self.assertNotIn("Partial estimate", answer)

    def test_no_cap(self):
        answer = self.simulate(dict(ARGS, budget=0))["answer"]
        self.assertIn("Budget fit unknown", answer)
        self.assertNotIn("Within budget", answer)

    def test_over_budget(self):
        answer = self.simulate(dict(ARGS, budget=15_000_000))["answer"]
        self.assertIn("All listed estimates exceed", answer)

    def test_cap_equality(self):
        args = dict(ARGS, budget=17_344_800)
        answer = shortlist(args, execute(self.db, "search_destinations", args))
        self.assertIn("17,344,800 toman | Within budget", answer)
        self.assertIn("Over budget", answer)

    def test_empty(self):
        self.assertIn("No matching", self.simulate(dict(ARGS, budget=1))["answer"])

    def test_mixed(self):
        answer = self.simulate(ARGS, [call("search_attractions", {"city":"Masal"}),
                                     call("create_itinerary", {"city":"Masal","days":2})])["answer"]
        self.assertIn("Attractions:", answer)
        self.assertIn("Day 2:", answer)
        self.assertIn("17,344,800 toman", answer)

    def test_bad_values(self):
        for v in (None, True, 1.5, -1):
            with self.assertRaises(ValueError):
                money(v)

    def test_audit_catches_regressions(self):
        missing = self.simulate(dict(ARGS, origin=""))
        full = self.simulate(ARGS)
        run = dict(results=[dict(id="TM08", turns=[missing]), dict(id="TM09", turns=[full])])
        self.assertFalse(any(audit(run).values()))
        missing["answer"] = missing["answer"].replace("affordability", "other costs")
        full["answer"] = full["answer"].replace("17,344,800", "17.3 million")
        self.assertTrue(all(audit(run).values()))
