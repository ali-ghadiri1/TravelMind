import json
import sqlite3
import unittest
from unittest.mock import Mock

from travelmind.agent import Agent, NOTICE, execute
from travelmind.storage import build


def call(budget):
    args = dict(city="Shiraz", guests=2, breakfast=True, arrival="2026-12-27", budget=budget)
    return dict(tool_calls=[dict(id=str(budget), type="function", function=dict(
        name="search_hotels", arguments=json.dumps(args)))])


class EnglishTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def test_budget_replay(self):
        client = Mock(side_effect=[call(3000000), {"content":"Four matches."},
                                   call(2600000), {"content":"Sasan."}])
        agent = Agent(self.db, client)
        self.assertIn(NOTICE, agent.reply("Shiraz demo, two with breakfast, 3M toman."))
        self.assertEqual(len(agent.trace[0][2]["offers"]), 4)
        self.assertIn(NOTICE, agent.reply("Lower it to 2.6M."))
        offers = agent.trace[0][2]["offers"]
        self.assertEqual([o["toman"] for o in offers], [2499000])

    def test_city(self):
        for city, count in [(" SHIRAZ ", 10), ("Yazd", 3)]:
            result = execute(self.db, "search_attractions", {"city":city})
            self.assertEqual(len(result["places"]), count)
