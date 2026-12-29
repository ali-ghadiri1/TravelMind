"""Offline checks for evaluation integrity, trace evidence and UI state."""
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from demo import respond
from scripts.generalization import load_cases, preflight, run_case, report, grade
from travelmind.agent import Agent
from travelmind.storage import build
from travelmind.tracing import Session


def call(**args):
    return {"tool_calls": [{"id":"t", "type":"function", "function":{
        "name":"create_itinerary", "arguments":json.dumps(args)}}]}


DONE = {"content":"[ITINERARY]"}


class QualityTests(unittest.TestCase):
    def test_inventory(self):
        cases = load_cases()
        self.assertEqual(len({c["steps"][0]["prompt"] for c in cases}), 20)
        self.assertEqual(sum(len(c["steps"]) for c in cases), 25)
        self.assertEqual(sum(c["kind"] == "memory" for c in cases), 5)

    def test_contracts(self):
        with patch("urllib.request.OpenerDirector.open", side_effect=AssertionError):
            self.assertEqual(preflight(load_cases()), 22)

    def test_no_oracle_in_model_input(self):
        client = Mock(return_value={"content":"How many days?"})
        case = load_cases()[3]
        self.assertTrue(run_case(case, client)["passed"])
        self.assertNotIn(case["expected"], str(client.call_args))

    def test_failed_answer(self):
        case = load_cases()[3]
        result = run_case(case, Mock(return_value={"content":"Sure."}))
        self.assertFalse(result["passed"])
        self.assertIn("answer", result["turns"][0]["flags"])
        self.assertIn("GX04 | FAIL", report(dict(model="mock", cases=[case], results=[result])))

    def test_forbidden_phrase(self):
        spec = dict(tool=None, patterns=[], forbid=["booking confirmed"])
        self.assertTrue(grade(spec, Mock(trace=[],events=[]), "Booking confirmed"))

    def test_demo_followup(self):
        model = Mock(side_effect=[call(city="Yazd", days=3, guests=2, origin="Tehran",
                                      budget=30000000), DONE, call(guests=3), DONE])
        state = respond("Plan a trip to Yazd", {}, model)
        new = respond("A friend is joining", state, model)
        self.assertEqual(state["itinerary"]["guests"], 2)
        self.assertEqual(new["itinerary"]["guests"], 3)
        self.assertIn("26,147,000", new["messages"][-1]["content"])
        self.assertNotIn("client", new)

    def test_trace_state(self):
        model = Mock(model="mock",side_effect=[call(city="Yazd",days=3),DONE,call(days=2),DONE])
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        build(db)
        with tempfile.TemporaryDirectory() as d:
            session = Session(Agent(db, model), d)
            session.reply("Plan three days in Yazd")
            session.reply("Only two days")
            first, second = map(json.loads, session.path.read_text().splitlines())
            self.assertEqual(first["state_after"], second["state_before"])
            self.assertEqual(second["state_before"]["itinerary"]["days"], 3)
            self.assertEqual(second["state_after"]["itinerary"]["days"], 2)
            self.assertEqual(second["schema_version"], 2)

    def test_wrong_city_is_flagged(self):
        case = load_cases()[8]
        result = run_case(case, Mock(side_effect=[call(city="Shiraz",days=14,pace="relaxed"),DONE]))
        self.assertIn("arguments", result["turns"][0]["flags"])
