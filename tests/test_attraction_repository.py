import csv
import sqlite3
import unittest
from pathlib import Path

from travelmind.storage import build
from travelmind.repositories.attraction_repository import find_places


class AttractionRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def test_masal_nature_places_are_returned(self):
        results = find_places(self.db, "Masal", category="nature")
        self.assertTrue(results)
        self.assertTrue(all(row["city"] == "masal" for row in results))
        self.assertTrue(all(row["category"] == "nature" for row in results))

    def test_persian_city_name_resolves(self):
        results = find_places(self.db, "ماسال")
        self.assertTrue(results)

    def test_unknown_city_returns_empty(self):
        self.assertEqual(find_places(self.db, "Atlantis"), [])

    def test_metadata_is_explicitly_pending_and_unknown(self):
        results = find_places(self.db, "Masal")
        row = next(item for item in results if item["name"] == "Olasbelangah")
        self.assertEqual(row["verification_status"], "pending")
        self.assertIsNone(row["latitude"])
        self.assertIsNone(row["visit_duration_min"])

    def test_verified_only_excludes_unverified_seed_data(self):
        self.assertEqual(find_places(self.db, "Masal", verified_only=True), [])

    def test_invalid_month_rejected(self):
        with self.assertRaises(ValueError):
            find_places(self.db, "Masal", month=13)


if __name__ == "__main__":
    unittest.main()
