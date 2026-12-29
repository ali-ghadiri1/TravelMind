
import sqlite3
import unittest

from travelmind.storage import build
from travelmind.services.budget import estimate, format_breakdown
from travelmind.agent import execute


class BudgetTests(unittest.TestCase):

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def test_unknown_origin(self):
        result = estimate(
            self.db, "masal", "", 2, 4, 7200000, 15000000
        )

        self.assertIsNone(result["total_toman"])
        self.assertEqual(result["budget_status"], "unknown")
        self.assertFalse(result["is_complete_estimate"])

        report = format_breakdown(result)
        self.assertIn("affordability", report.lower())

    def test_total(self):
        result = estimate(
            self.db, "masal", "Tehran", 2, 4, 7200000, 15000000
        )

        components = (
            "lodging_toman",
            "meals_toman",
            "activities_toman",
            "local_transport_toman",
            "intercity_allowance_toman",
            "contingency_toman",
        )

        self.assertEqual(
            result["total_toman"],
            sum(result[key] for key in components)
        )

        self.assertEqual(result["budget_status"], "over_estimate")
        self.assertEqual(
            result["remaining_toman"],
            15000000 - result["total_toman"]
        )

        report = format_breakdown(result)
        self.assertIn(f"{result['total_toman']:,}", report)

    def test_rank_integration(self):
        result = execute(
            self.db,
            "search_destinations",
            {
                "interests": ["nature"],
                "guests": 2,
                "days": 4,
                "budget": 15000000,
                "month": 7,
                "origin": "Tehran",
            },
        )

        self.assertTrue(
            all("trip_cost" in item for item in result["destinations"])
        )

    def test_invalid_money_inputs_rejected(self):
        for value in (True, 1.5, "15000000"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    estimate(
                        self.db, "masal", "Tehran",
                        2, 4, 7200000, value
                    )

    def test_zero_budget_is_unknown(self):
        result = estimate(
            self.db, "masal", "Tehran", 2, 4, 7200000, 0
        )

        self.assertEqual(result["budget_status"], "unknown")
        self.assertIsNone(result["remaining_toman"])


if __name__ == "__main__":
    unittest.main()
