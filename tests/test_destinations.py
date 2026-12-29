import sqlite3
import unittest
from travelmind.storage import build
from travelmind.agent import execute

class DestinationTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:'); self.addCleanup(self.db.close); build(self.db)
    def test_coverage(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM cities').fetchone()[0],15)
        self.assertEqual(self.db.execute('SELECT count(*) FROM simulated_rooms').fetchone()[0],42)
        self.assertFalse(self.db.execute('PRAGMA foreign_key_check').fetchall())
    def test_rank(self):
        result=execute(self.db,'search_destinations',dict(interests=['nature','quiet','cool_weather'],guests=2,days=4,budget=30000000,month=0))
        self.assertEqual(result['destinations'][0]['city'],'Masal')
        self.assertNotIn('cool_weather',result['destinations'][0]['matched'])
    def test_budget(self):
        self.assertFalse(execute(self.db,'search_destinations',dict(interests=['nature'],guests=2,days=4,budget=100,month=7))['destinations'])
    def test_synthetic(self):
        args=dict(city='Masal',guests=2,budget=10000000,arrival='2027-07-01',breakfast=False)
        result=execute(self.db,'search_hotels',args)
        self.assertEqual(result['source_type'],'simulated')
        self.assertTrue(result['offers'])
        self.assertTrue(all(x['property_is_fictional'] for x in result['offers']))
        self.assertEqual(result,execute(self.db,'search_hotels',args))
