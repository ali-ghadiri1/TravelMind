import json
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from travelmind.agent import Agent, execute
from travelmind.storage import build
from travelmind.tracing import Session


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        build(self.db)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.client = Mock(model="mock")
        self.agent = Agent(self.db, self.client)

    def test_categories(self):
        def query(category):
            return execute(self.db, "search_attractions", dict(city="Shiraz", category=category))["places"]
        self.assertEqual(len(query("all")), 10)
        self.assertEqual(len(query("history")), 4)
        self.assertTrue(all(c == "history" for _, c in query("history")))
        with self.assertRaises(ValueError):
            query("unknown")

    @patch.dict("os.environ", AVALAI_API_KEY="test-secret")
    def test_transcript(self):
        args = dict(city="Shiraz", category="history")
        call = dict(id="1", function=dict(name="search_attractions", arguments=json.dumps(args)))
        self.client.side_effect = [{"tool_calls":[call]}, {"content":"Four."}, RuntimeError("test-secret")]
        session = Session(self.agent, self.folder)
        session.reply("history test-secret")
        with self.assertRaises(RuntimeError):
            session.reply("retry")
        raw = session.path.read_text()
        self.assertNotIn("test-secret", raw)
        first, second = map(json.loads, raw.splitlines())
        self.assertEqual(first["model_attempts"], 2)
        self.assertEqual(len(first["tools"][0]["result"]["places"]), 4)
        self.assertEqual(second["error"], "RuntimeError")
        self.assertEqual(second["tools"], [])
        self.assertEqual(second["turn"], 2)

    def test_opt_in(self):
        self.assertIsNone(Session(self.agent).path)

    def test_invalid_call(self):
        call = dict(id="1", function=dict(name="search_attractions", arguments="{"))
        self.client.side_effect = [{"tool_calls":[call]}, {"content":"Please clarify."}]
        session = Session(self.agent, self.folder)
        session.reply("Landmarks")
        self.assertIn("error", json.loads(session.path.read_text())["tools"][0]["result"])
