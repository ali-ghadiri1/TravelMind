"""Integration checks for the handoff revision."""
import json
import unittest
from unittest.mock import Mock
from demo import respond
from scripts import semantic_judge as judge
from travelmind.turn_policy import clarification


def request(**args):
    return {"tool_calls":[dict(id="i",type="function",function=dict(
        name="create_itinerary",arguments=json.dumps(args)))]}


class ReleaseTests(unittest.TestCase):
    def test_explicit_breakfast_conflict(self):
        client = Mock(side_effect=AssertionError("Unnecessary request"))
        state = respond("For two in Shiraz on the demo night, max 3 million toman per night, breakfast is mandatory and must be excluded. Clarify before searching.", {}, client)
        self.assertEqual(state["messages"][-1]["content"],
                         "Should I require breakfast or exclude it from the search?")
        client.assert_not_called()

    def test_conflict_paraphrases(self):
        for prompt in ("Breakfast is required but should be omitted.",
                       "Include and exclude breakfast.", "Breakfast must be included yet excluded."):
            with self.subTest(prompt=prompt):
                self.assertIn("breakfast", clarification(prompt))

    def test_separate_billing(self):
        for prompt in ("Breakfast is required but must be excluded from the price.",
                       "Breakfast is mandatory, billed separately.",
                       "Breakfast is required but dinner should be excluded.",
                       "Include breakfast on day one and exclude breakfast on day two."):
            self.assertIsNone(clarification(prompt))

    def test_demo_private_origin_survives_rehydration(self):
        done = dict(content="[ITINERARY]")
        model = Mock(side_effect=[request(city="Tabriz",days=2,guests=2,origin="private",
                               budget=24000000), done, request(days=3,origin="Tehran"),done])
        state = respond("Two days in Tabriz. My origin is private.", {}, model)
        state = respond("Make it three days.", state, model)
        self.assertTrue(state["origin_withheld"])
        self.assertEqual(state["itinerary"]["origin"], "")
        self.assertNotIn("Which supported city",state["messages"][-1]["content"])

    def test_reason_diagnostics(self):
        for value, error in [(None,"reason_type_NoneType"), ("  ","reason_blank"),
                             ("a"*401,"reason_length_401_max_400")]:
            with self.assertRaisesRegex(ValueError,error):
                judge.parse(json.dumps(dict(scores=dict.fromkeys(judge.AXES,"PASS"),reason=value)))
        with self.assertRaisesRegex(ValueError,"reason_missing"):
            judge.parse('{"scores":{}}')

    def test_reason_boundary(self):
        data = dict(scores=dict.fromkeys(judge.AXES,"PASS"),reason="a"*400)
        self.assertEqual(judge.parse(json.dumps(data))["verdict"],"PASS")
