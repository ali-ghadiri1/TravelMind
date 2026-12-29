"""Contract checks for the evaluation harness, always offline."""
import json
import unittest
from unittest.mock import Mock, patch

from scripts.evaluate import SUITE, check, report, run_case

CASES = json.loads(SUITE.read_text(encoding="utf-8"))


class EvaluationTests(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(set(c["id"] for c in CASES)), 20)
        self.assertEqual(sum(len(c["steps"]) for c in CASES), 24)
        self.assertEqual(len(set(c["steps"][0]["prompt"] for c in CASES)), 20)

    def test_no_network(self):
        with patch("urllib.request.OpenerDirector.open", side_effect=AssertionError):
            for case in CASES:
                with self.subTest(case=case["id"]):
                    self.assertTrue(run_case(case)["passed"])

    def test_wrong_tool(self):
        self.assertTrue(check(CASES[0]["steps"][0], [], "Historical sample Sasan"))

    def test_missing_is_not_null(self):
        spec = CASES[7]["steps"][0]
        errors = check(spec, [(spec["tool"], spec["arguments"], {})], "partial")
        self.assertIn("missing", errors[0])

    def test_wrong_answer(self):
        self.assertFalse(run_case(CASES[3], Mock(return_value={"content": "Book now"}))["passed"])

    def test_limit_is_failure(self):
        case = CASES[4]
        message = {"tool_calls": [{"id":"1","function":{"name":"search_attractions",
                   "arguments":json.dumps(case["steps"][0]["arguments"])}}]}
        result = run_case(case, Mock(return_value=message))
        self.assertFalse(result["passed"])
        self.assertEqual(result["turns"][0]["attempts"], 4)

    def test_report_regression(self):
        case = CASES[3]
        current = run_case(case, Mock(return_value={"content":"No"}))
        run = dict(mode="scripted", model="fixture", cases=[case], results=[current])
        self.assertIn("PASS → FAIL", report(run, dict(results=[run_case(case)])))
