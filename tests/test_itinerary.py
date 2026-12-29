"""Offline integration tests against the local CSV snapshot."""
import json
import sqlite3
import unittest

from travelmind.services.itinerary import create_itinerary
from travelmind.storage import build


class ItineraryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def plan(self, city="Masal", days=4, **options):
        return create_itinerary(self.db, city, days, **options)

    def test_sparse_city(self):
        plan = self.plan()
        self.assertEqual(plan["coverage"], "partial")
        self.assertEqual(plan["free_days"], [3, 4])
        self.assertEqual([len(d["stops"]) for d in plan["days"]], [1, 1, 0, 0])

    def test_strict_category(self):
        plan = self.plan(category=" Nature ")
        self.assertEqual(plan["free_days"], [2, 3, 4])
        self.assertEqual(plan["days"][0]["stops"][0]["name"], "Olasbelangah")

    def test_pace_and_uniqueness(self):
        for pace, cap in [("relaxed", 1), ("balanced", 2), ("packed", 3)]:
            plan = self.plan("Shiraz", 3, pace=pace)
            self.assertEqual(plan["coverage"], "all_days")
            names = set()
            for day in plan["days"]:
                self.assertEqual(len(day["stops"]), cap)
                names.update(s["name"] for s in day["stops"])
            self.assertEqual(len(names), 3 * cap)
            self.assertTrue(all(name.isascii() for name in names))

    def test_deterministic_serializable(self):
        self.assertEqual(self.plan("ماسال"), json.loads(json.dumps(self.plan())))

    def test_unknown_city(self):
        with self.assertRaises(ValueError):
            self.plan("Unknown")

    def test_pending_has_no_timing_or_fee_claims(self):
        stop = self.plan(month=7)["days"][0]["stops"][0]
        self.assertEqual(stop["verification_status"], "pending")
        self.assertIsNone(stop["seasonal_match"])
        self.assertEqual(set(stop), {"name", "category", "verification_status", "seasonal_match"})

    def test_no_verified_matches(self):
        plan = self.plan(verified_only=True)
        self.assertEqual(plan["coverage"], "empty")
        self.assertEqual(plan["free_days"], [1, 2, 3, 4])

    def test_review_exclusions(self):
        self.db.execute("""UPDATE place_details SET verification_status =
            CASE WHEN name='Olasbelangah' THEN 'rejected' ELSE 'needs_review' END
            WHERE city='masal'""")
        self.assertEqual(self.plan()["coverage"], "empty")

    def test_verified_seasonal_priority(self):
        self.db.execute("""UPDATE place_details SET verification_status='verified',
            best_months=CASE WHEN name='Olasbelangah' THEN '6,7' ELSE '1' END
            WHERE city='masal'""")
        for month, expected in [(7, "Olasbelangah"), (1, "Masal highlands")]:
            result = self.plan(days=1, month=month, pace="relaxed", verified_only=True)
            self.assertEqual(result["days"][0]["stops"][0]["name"], expected)

    def test_validation(self):
        for options in ({"days": True}, {"days": 0}, {"days": 15}, {"days": 1.5},
                        {"month": 0}, {"pace": []}, {"pace": "fast"},
                        {"category": " "}, {"verified_only": 1}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.plan(**options)
