import json
import sqlite3
import unittest
from unittest.mock import Mock
from travelmind.agent import Agent
from travelmind.storage import build


def call(args):
    return {'tool_calls':[{'id':'one','function':{'name':'search_destinations','arguments':json.dumps(args)}}]}

class StateTests(unittest.TestCase):
    def test_followup_and_recovery(self):
        db=sqlite3.connect(':memory:'); self.addCleanup(db.close); build(db)
        initial=dict(interests=['nature','quiet','cool_weather'],guests=2,days=4,budget=30000000,month=0)
        client=Mock(side_effect=[call(initial),{'content':'Shortlist'}, {'tool_calls':[{}]*5},call({'month':7,'origin':'Tehran'}),{'content':'Updated'}])
        agent=Agent(db,client)
        agent.reply('Four days for two')
        agent.reply('We are traveling from Tehran in July.')
        self.assertEqual(agent.destination_state,{**initial,'month':7,'origin':'Tehran'})
        self.assertEqual(agent.trace[0][2]['origin'],'Tehran')
        self.assertEqual(agent.events[0]['error'],'invalid_tool_call_batch')
        self.assertEqual(agent.attempts,3)
        self.assertEqual(Agent(db,client).destination_state,{})
