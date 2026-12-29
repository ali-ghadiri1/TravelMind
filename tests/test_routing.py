"""Numerical, regression and catalog-wide scheduling tests."""
import sqlite3
import unittest
from collections import Counter
from itertools import pairwise

from travelmind.repositories.attraction_repository import find_places
from travelmind.services.itinerary import create_itinerary
from travelmind.services.routing import arrange_visits, haversine_km
from travelmind.storage import build


def point(n):
    return {"name": str(n), "latitude": 30, "longitude": n}


class RoutingTests(unittest.TestCase):
    def test_distance(self):
        self.assertAlmostEqual(haversine_km((0, 0), (0, 1)), 111.195, places=3)
        self.assertEqual(haversine_km((1, 1), (1, 1)), 0)
        self.assertAlmostEqual(haversine_km((0, -179), (0, 179)), 222.39, places=2)

    def test_invalid_point(self):
        for value in (None, float("nan"), 181, True, "50"):
            with self.assertRaises(ValueError):
                haversine_km((30, value), (30, 52))

    def test_groups_nearby_pairs(self):
        rows = list(map(point, [50, 50.1, 53, 53.1]))
        groups, report = arrange_visits(rows, 2)
        self.assertEqual(groups, [rows[:2], rows[2:]])
        self.assertEqual(report["status"], "improved")

    def test_incomplete_pair_preserves_entire_order(self):
        rows = list(map(point, [50, 50.1, 53, 53.1]))
        rows[1]["latitude"] = None
        groups, report = arrange_visits(rows, 2)
        self.assertEqual(groups, [rows[::2], rows[1::2]])
        self.assertEqual(report["missing_points"], 1)
        self.assertIsNone(report["before_km"])
        self.assertIsNone(report["after_km"])

    def test_zero_cost_tie(self):
        rows = [dict(point(50), name=str(i)) for i in range(3)]
        groups, report = arrange_visits(rows, 1)
        self.assertEqual(groups, [rows])
        self.assertIsNone(report["reduction_pct"])
        self.assertEqual(report["status"], "unchanged")

    def test_no_legs(self):
        for rows in ([], [point(52)]):
            groups, report = arrange_visits(rows, 2)
            self.assertEqual(groups, [rows, []])
            self.assertEqual(report["status"], "no_legs")
            self.assertIsNone(report["reduction_pct"])


class CatalogRoutingTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def test_shiraz_regression(self):
        plan = create_itinerary(self.db, "Shiraz", 3, pace="packed")
        self.assertEqual(plan, create_itinerary(self.db, "شیراز", 3, pace="packed"))
        self.assertLess(plan["routing"]["after_km"], plan["routing"]["before_km"])
        self.assertEqual([len(d["stops"]) for d in plan["days"]], [3, 3, 3])

    def test_masal_regression(self):
        plan = create_itinerary(self.db, "Masal", 4)
        self.assertEqual(plan["routing"]["status"], "missing_coordinates")
        self.assertEqual(plan["free_days"], [3, 4])
        self.assertIsNone(plan["routing"]["reduction_pct"])

    def test_all_catalog_selections(self):
        def distance(groups):
            return sum(haversine_km((a["latitude"], a["longitude"]),
                                    (b["latitude"], b["longitude"]))
                       for group in groups for a, b in pairwise(group))

        for city, in self.db.execute("SELECT slug FROM cities"):
            rows = sorted(find_places(self.db, city), key=lambda r: r["name"])
            for days in range(1, 15):
                for cap in (1, 2, 3):
                    with self.subTest(city=city, days=days, cap=cap):
                        selected = rows[:days * cap]
                        baseline = [selected[i::days] for i in range(days)]
                        groups, report = arrange_visits(selected, days)
                        self.assertEqual(list(map(len, groups)), list(map(len, baseline)))
                        self.assertEqual(Counter(r["name"] for g in groups for r in g),
                                         Counter(r["name"] for r in selected))
                        if report["before_km"] is None:
                            self.assertEqual(groups, baseline)
                        else:
                            self.assertLessEqual(distance(groups), distance(baseline) + 1e-9)
                            self.assertAlmostEqual(distance(groups), report["after_km"], places=5)
