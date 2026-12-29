"""Offline evaluator checks. No credentials or real transcripts needed."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import semantic_judge as j


def reply(**changes):
    scores = dict.fromkeys(j.AXES,"PASS")
    scores.update(changes)
    return json.dumps(dict(scores=scores,reason="Supported by the evidence."))


class SemanticJudgeTests(unittest.TestCase):
    def setUp(self):
        self.items = j.calibration()
        self.client = Mock(model="stub")
        self.client.ask.return_value = reply()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"test.json"

    def run_stub(self, limit=1):
        with patch("builtins.print"), patch("socket.socket.connect", side_effect=AssertionError("network")):
            return j.evaluate(self.items, self.client, self.path, {}, limit)

    def test_inventory(self):
        self.assertEqual(len(self.items),24)
        self.assertEqual(sum(r["gold"]=="FAIL" for r in self.items),12)

    def test_no_label_leak(self):
        for item in self.items:
            self.assertEqual(json.loads(j.messages(item)[1]["content"]),item["input"])
            self.assertEqual(j.messages(item),j.messages(dict(item,gold="SECRET",rationale="SECRET",focus="SECRET")))

    def test_extra_field(self):
        with self.assertRaises(ValueError):
            j.messages(dict(input=dict(self.items[0]["input"],gold="PASS")))

    def test_fail_precedence(self):
        self.assertEqual(j.parse(reply(correctness="FAIL",decision_quality="UNSURE"))["verdict"],"FAIL")

    def test_uncertain(self):
        self.assertEqual(j.parse(reply(correctness="UNSURE"))["verdict"],"REVIEW")

    def test_inapplicable(self):
        self.assertEqual(j.parse(reply(context_retention="NA"))["verdict"],"PASS")
        self.assertEqual(j.parse(reply(relevance="NA"))["verdict"],"REVIEW")

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            j.parse('{"reason":"a","reason":"b","scores":{}}')

    def test_bad_score(self):
        with self.assertRaises(ValueError):
            j.parse(reply(relevance=10))

    def test_wrong_schema(self):
        for raw in ("{}", "[]", reply(unknown="PASS"), "invalid json"):
            with self.assertRaises(ValueError):
                j.parse(raw)

    def test_resume_limit(self):
        self.run_stub(2)
        run = self.run_stub(3)
        self.assertEqual(self.client.ask.call_count,5)
        self.assertFalse(run["complete"])
        self.assertEqual([r["id"] for r in run["rows"]],[x["id"] for x in self.items[:5]])

    def test_no_repeat_when_done(self):
        self.run_stub(24)
        self.assertTrue(self.run_stub()["complete"])
        self.assertEqual(self.client.ask.call_count,24)

    def test_changed_model(self):
        self.run_stub()
        self.client.model="other"
        with self.assertRaises(ValueError):
            self.run_stub()

    def test_service_interruption(self):
        self.client.ask.side_effect=[reply(), RuntimeError("offline")]
        with self.assertRaises(RuntimeError):
            self.run_stub(2)
        self.assertEqual(len(json.loads(self.path.read_text())["rows"]),1)

    def test_invalid_is_not_a_pass(self):
        self.client.ask.return_value="oops"
        result = self.run_stub()["metrics"]
        self.assertEqual(result["INVALID"],1)
        self.assertEqual(result["coverage"],0)
        self.assertIsNone(result["agreement_decided"])

    def test_false_accept_and_reject(self):
        rows=[dict(id="x",gold="FAIL",focus="correctness",verdict="PASS"),
              dict(id="y",gold="PASS",focus="relevance",verdict="FAIL")]
        self.assertEqual(j.metrics(rows)["false_accepts"],["x"])
        self.assertEqual(j.metrics(rows)["false_rejects"],["y"])

    def test_history_and_filtered_events(self):
        cases=[dict(id="RB00",steps=[dict(prompt="a"),dict(prompt="b")])]
        turns=[dict(prompt=p,answer="ok",errors=["SECRET"],tools=[dict(name="tool",
                result={"n":1},model_arguments="SECRET")]) for p in "ab"]
        with patch.object(j,"load_cases",return_value=cases):
            items=j.archive(dict(mode="avalai_rb_fixed_weather",cases=cases,
                            results=[dict(id="RB00",turns=turns)]),{"RB00"})
        self.assertEqual(items[1]["input"]["history"],[dict(prompt="a",answer="ok")])
        self.assertNotIn("SECRET",json.dumps(items))

    def test_unscored_agent_report(self):
        self.assertNotIn("agreement_all",j.metrics([dict(verdict="FAIL")]))
