import json
import sqlite3
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError

from travelmind.agent import Agent, execute, NOTICE
from travelmind.avalai import AvalAI, ENDPOINT
from travelmind.storage import build

ARGS = dict(city="شیراز", arrival="2026-12-27", guests=2, budget=3000000, breakfast=True)
CALL = dict(tool_calls=[dict(id="one", type="function", function=dict(
    name="search_hotels", arguments=json.dumps(ARGS)))])


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)

    def test_round_trip(self):
        model = Mock(side_effect=[CALL, {"content":"Answer"}, {"content":"Continue"}])
        agent = Agent(self.db, model)
        self.assertEqual(agent.reply("Demo"), "Answer\n\n" + NOTICE)
        response = model.call_args.args[0][-1]
        self.assertEqual(response["tool_call_id"], "one")
        self.assertEqual(len(json.loads(response["content"])["offers"]), 4)
        agent.reply("Continue")
        self.assertEqual(model.call_args.args[0][-2]["content"], "Answer\n\n" + NOTICE)

    def test_limit(self):
        agent = Agent(self.db, Mock(return_value=CALL))
        with self.assertRaises(RuntimeError):
            agent.reply("demo")
        self.assertEqual(agent.client.call_count, 4)
        self.assertFalse(agent.turns)

    def test_validation(self):
        for args in (dict(ARGS, budget=True), dict(ARGS, guests=-1), dict(ARGS, extra=0)):
            with self.assertRaises(ValueError):
                execute(self.db, "search_hotels", args)
        with self.assertRaises(ValueError):
            execute(self.db, "run", ARGS)

    def test_landmarks(self):
        self.assertEqual(len(execute(self.db, "search_attractions", {"city":"شیراز"})["places"]),10)

    def test_transport(self):
        api = AvalAI("mock-only")
        api.http = Mock()
        api.http.open.side_effect = HTTPError(ENDPOINT,401,"mock-only",{},None)
        with self.assertRaisesRegex(RuntimeError, "401") as error:
            api([], [])
        self.assertNotIn("mock-only", str(error.exception))
        req = api.http.open.call_args.args[0]
        self.assertEqual(req.full_url, ENDPOINT)
        self.assertEqual(req.get_header("Authorization"), "Bearer mock-only")
        self.assertEqual(json.loads(req.data)["model"], "gpt-4.1-mini")
