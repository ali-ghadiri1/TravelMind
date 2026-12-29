"""Offline checks for group cost, alternatives and stateful revisions."""
import json
import sqlite3
import unittest
from unittest.mock import Mock

from travelmind.agent import Agent, execute, render_plan
from travelmind.storage import build

TRIP = dict(city="Shiraz", days=3, guests=2, origin="Tehran", budget=15_000_000, pace="packed")


def call(**args):
    return {"tool_calls": [{"type": "function", "id": "p", "function": {
        "name": "create_itinerary", "arguments": json.dumps(args)}}]}


class ItineraryBudgetTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def plan(self, **kw):
        return execute(self.db, "create_itinerary", {**TRIP, **kw})

    def test_shorter_option_keeps_original(self):
        plan = self.plan()
        self.assertEqual(len(plan["days"]), 3)
        self.assertEqual(plan["trip_cost"]["remaining_toman"], -4_726_300)
        self.assertEqual(plan["shorter_option"], dict(days=2, total_toman=14_226_300))
        self.assertIn("19,726,300 toman", render_plan(plan))

    def test_exact_cap(self):
        plan = self.plan(budget=19_726_300)
        self.assertEqual(plan["trip_cost"]["budget_status"], "within_estimate")
        self.assertEqual(plan["trip_cost"]["remaining_toman"], 0)
        self.assertNotIn("shorter_option", plan)

    def test_missing_origin(self):
        for origin in ("", "Atlantis"):
            plan = self.plan(origin=origin)
            self.assertIsNone(plan["trip_cost"]["total_toman"])
            self.assertEqual(plan["trip_cost"]["partial_subtotal_toman"], 11_500_000)
            self.assertNotIn("shorter_option", plan)
            self.assertIn("leaving from", render_plan(plan))

    def test_unknown_cap(self):
        cost = self.plan(budget=0)["trip_cost"]
        self.assertIsNone(cost["remaining_toman"])
        self.assertEqual(cost["budget_status"], "unknown")

    def test_odd_group_and_day_trip(self):
        self.assertEqual(self.plan(guests=3)["trip_cost"]["lodging_toman"], 14_000_000)
        day = self.plan(days=1, guests=3)
        self.assertEqual(day["cost_inputs"]["rooms"], 0)
        self.assertEqual(day["trip_cost"]["lodging_toman"], 0)

    def test_missing_guests(self):
        plan = self.plan(guests=0)
        self.assertNotIn("trip_cost", plan)
        self.assertIn("How many", render_plan(plan))

    def test_unpriced_default(self):
        plan = execute(self.db, "create_itinerary", dict(city="Masal", days=2))
        self.assertNotIn("trip_cost", plan)
        self.assertNotIn("cost_question", plan)

    def test_invalid_args(self):
        for kw in (dict(guests=True), dict(guests=21), dict(origin=3), dict(budget=False),
                   dict(budget=-1), dict(budget=1.5)):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.plan(**kw)

    def test_no_affordable_length(self):
        plan = self.plan(budget=100)
        self.assertNotIn("shorter_option", plan)
        self.assertIn("No shorter duration", render_plan(plan))

    def test_agrees_with_ranking(self):
        result = execute(self.db, "search_destinations", dict(interests=["nature", "quiet"],
                         guests=2, days=4, budget=30_000_000, origin="Tehran", month=7))
        for item in result["destinations"]:
            plan = self.plan(city=item["city"], days=4, budget=30_000_000)
            self.assertEqual(plan["trip_cost"], item["trip_cost"])
        self.assertTrue(result["destinations"])

    def test_followup_and_new_trip(self):
        done = {"content": "The price is 999 toman."}
        client = Mock(side_effect=[call(**dict(TRIP, budget=30_000_000)), done,
                                   call(budget=15_000_000), done, call(days=2), done,
                                   call(new_trip=True, city="Masal", days=3), done])
        agent = Agent(self.db, client)
        first = agent.reply("Three days")
        self.assertNotIn("999 toman", first)
        self.assertIn("Budget remaining", first)
        self.assertIn("Shorter option", agent.reply("Lower the cap"))
        self.assertEqual(agent.itinerary_state["days"], 3)
        self.assertIn("773,700 toman", agent.reply("Accept two days"))
        self.assertEqual(agent.itinerary_state["origin"], "Tehran")
        self.assertNotIn("Group estimate", agent.reply("Start fresh"))

    def test_no_forecast_with_costs(self):
        provider = Mock()
        provider.forecast_many.return_value = {}
        plan = execute(self.db, "create_itinerary", dict(TRIP, start_date="2027-03-15",
                       weather_aware=True), provider)
        answer = render_plan(plan)
        self.assertIn("No usable forecasts", answer)
        self.assertIn("Budget shortfall", answer)
