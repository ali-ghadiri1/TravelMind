import sqlite3
import unittest
from travelmind.storage import build
from travelmind.services.market_simulator import simulated_offers
from travelmind.agent import execute


class MarketSimulationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def test_is_deterministic_for_same_date(self):
        first = simulated_offers(self.db, "شیراز", 2, 20_000_000, "2027-01-05", True)
        second = simulated_offers(self.db, "شیراز", 2, 20_000_000, "2027-01-05", True)
        self.assertEqual(first, second)

    def test_every_offer_is_explicitly_simulated(self):
        offers = simulated_offers(self.db, "شیراز", 2, 20_000_000, "2027-01-05", True)
        self.assertTrue(offers)
        self.assertTrue(all(o["source_type"] == "simulated" for o in offers))
        self.assertTrue(all(o["availability_is_simulated"] for o in offers))
        self.assertTrue(all(o["base_source_type"] == "historical_observation" for o in offers))

    def test_budget_is_applied_to_simulated_price(self):
        offers = simulated_offers(self.db, "شیراز", 2, 2_000_000, "2027-01-05", True)
        self.assertTrue(all(o["toman"] <= 2_000_000 for o in offers))

    def test_agent_marks_non_snapshot_date_as_simulated(self):
        result = execute(self.db, "search_hotels", {
            "city": "Shiraz", "guests": 2, "budget": 20_000_000,
            "arrival": "2027-01-05", "breakfast": True,
        })
        self.assertEqual(result["source_type"], "simulated")
        self.assertFalse(result["live"])

    def test_archived_date_remains_historical(self):
        result = execute(self.db, "search_hotels", {
            "city": "Shiraz", "guests": 2, "budget": 3_000_000,
            "arrival": "2026-12-27", "breakfast": True,
        })
        self.assertEqual(result["source_type"], "historical_snapshot")


if __name__ == "__main__":
    unittest.main()
