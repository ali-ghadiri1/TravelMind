import sqlite3
import unittest
from travelmind.storage import build, classify, read_rows
from travelmind.tools import options, attractions


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def search(self, guests=2, budget=3000000, date="2026-12-27", breakfast=True):
        return options(self.db, guests, budget, date, breakfast)

    def test_rebuild(self):
        build(self.db)
        self.assertEqual(self.db.execute("SELECT count(*) FROM rates").fetchone()[0], 33)
        self.assertEqual(self.db.execute("SELECT count(*) FROM places WHERE city='shiraz'").fetchone()[0], 10)

    def test_breakfast_and_unique_hotels(self):
        self.assertEqual([r[2] for r in self.search()], [2499000,2690000,2700000,2852000])

    def test_room_only(self):
        self.assertEqual(self.search(breakfast=False)[0][2], 2200000)

    def test_no_hourly_or_trade_or_single_use(self):
        self.assertFalse(self.search(budget=2498999))

    def test_inclusive_limit(self):
        self.assertEqual(len(self.search(budget=2499000)), 1)

    def test_capacity(self):
        self.assertFalse(self.search(guests=3))
        self.assertEqual(len(self.search(guests=5, budget=3800000, breakfast=False)), 1)

    def test_unknown_date(self):
        self.assertFalse(self.search(date="2026-12-28"))

    def test_mismatch(self):
        with self.assertRaises(ValueError):
            classify(dict(next(read_rows("rates.csv")), arrival="2026-12-26"))

    def test_bad_party(self):
        with self.assertRaises(ValueError):
            self.search(guests=0)

    def test_quarantine(self):
        counts = dict(self.db.execute("SELECT status,count(*) FROM rates GROUP BY status"))
        self.assertEqual(counts, dict(hourly=3, restricted=1, b2b=5, breakfast=21, room_only=3))

    def test_places(self):
        self.assertEqual(len(attractions(self.db, "شیراز", "garden")), 2)
        self.assertTrue(attractions(self.db, "یزد"))

    def test_two_cities(self):
        def fixture(name):
            yield from read_rows(name)
            if name == "cities.csv":
                yield dict(slug="test", name="Test")
            if name == "rates.csv":
                row = next(read_rows(name))
                yield dict(row, city="Test", url=row["url"].replace("/shiraz/", "/test/"))
        build(self.db, fixture)
        self.assertEqual(len(options(self.db, 1, 2000000, "2026-12-27", city="Test")), 1)
        self.assertFalse(options(self.db, 1, 2000000, "2026-12-27", city="یزد"))
        self.assertFalse(self.db.execute("PRAGMA foreign_key_check").fetchall())

    def test_rollback(self):
        def corrupt(name):
            yield from read_rows(name)
            if name == "rates.csv":
                yield dict(next(read_rows(name)), toman=-1)
        with self.assertRaises(ValueError):
            build(self.db, corrupt)
        self.assertEqual(len(self.search()), 4)
