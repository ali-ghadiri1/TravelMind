"""Offline release checks for the attraction coordinate snapshot."""
import math
import sqlite3
import unittest

from travelmind.storage import build
from travelmind.repositories.attraction_repository import find_places


class CoordinateTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        build(self.db)
        self.rows = self.db.execute("""
            SELECT d.*, c.latitude AS city_lat, c.longitude AS city_lon
            FROM place_details d JOIN cities c ON c.slug=d.city
        """).fetchall()
        self.located = [r for r in self.rows if r["latitude"] is not None]

    def test_inventory(self):
        count = self.db.execute("SELECT COUNT(*) FROM places").fetchone()[0]
        self.assertEqual(len(self.rows), count)
        self.assertGreaterEqual(count, 51)
        self.assertGreaterEqual(len(self.located), 41)

    def test_paired_coordinates(self):
        for r in self.rows:
            self.assertEqual(r["latitude"] is None, r["longitude"] is None, r["name"])

    def test_region_sanity(self):
        # A generous envelope catches swapped axes and incorrect countries.
        for r in self.located:
            with self.subTest(place=r["name"]):
                self.assertTrue(24 <= r["latitude"] <= 41)
                self.assertTrue(43 <= r["longitude"] <= 64)
                self.assertLess(math.hypot(r["latitude"] - r["city_lat"],
                                           r["longitude"] - r["city_lon"]), 1.5)

    def test_individual_sources(self):
        sources = set()
        for r in self.located:
            with self.subTest(place=r["name"]):
                self.assertRegex(r["source_url"] or "", r"^https://www\.wikidata\.org/wiki/Q[0-9]+$")
                self.assertNotIn(r["source_url"], sources)
                self.assertIn("2026-12-28", r["source_note"])
                sources.add(r["source_url"])

    def test_no_city_center_substitution(self):
        for r in self.located:
            self.assertNotEqual((r["latitude"], r["longitude"]),
                                (r["city_lat"], r["city_lon"]), r["name"])

    def test_coordinate_is_not_visit_verification(self):
        tomb = next(r for r in find_places(self.db, "Shiraz") if r["name"] == "آرامگاه حافظ")
        self.assertAlmostEqual(tomb["latitude"], 29.625, delta=0.002)
        self.assertAlmostEqual(tomb["longitude"], 52.558, delta=0.002)
        self.assertEqual(tomb["verification_status"], "pending")
        for field in ("opening_hours", "estimated_fee_toman", "visit_duration_min"):
            self.assertIsNone(tomb[field])
