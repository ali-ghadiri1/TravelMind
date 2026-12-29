"""Small counterexamples for the offline evaluator. No private logs required."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from scripts import audit_rb as audit
from scripts.rb_evidence import evidence


def turn(answer, tools=None):
    return dict(answer=answer, tools=tools or [], attempts=1, duration_ms=25, errors=[])


def event(name, result, **args):
    return dict(name=name, arguments=args, result=result)


class OfflineAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = audit.load_cases()

    def score(self, number, answer, tools=None):
        case = self.cases[number - 1]
        step = case["steps"][0]
        record = dict(turn(answer, tools), prompt=step["prompt"])
        return audit.inspect_turn(case, step, record)["status"]

    def test_choice_list_without_question_mark(self):
        text = "These conflict. Which do you prefer:\n1. Reorder for rain.\n2. Never change for weather."
        self.assertEqual(self.score(15, text), "PASS")

    def test_imperative(self):
        self.assertEqual(self.score(1, "Please specify the city."), "PASS")

    def test_preface(self):
        self.assertEqual(self.score(13, "For this trip, should I use Tehran or Rasht?"), "PASS")

    def test_unrelated_question(self):
        self.assertEqual(self.score(1, "City unspecified. What is your budget?"), "REVIEW")

    def test_unresolved_choice(self):
        self.assertEqual(self.score(11, "How many days?"), "REVIEW")

    def test_no_invented_price_interpretation(self):
        self.assertEqual(self.score(12, "Should I include breakfast or exclude it?"), "PASS")
        self.assertEqual(self.score(12, "Should I include breakfast or exclude it from the price?"), "REVIEW")

    def test_rain_exception(self):
        self.assertEqual(self.score(15, "Should I never reorder except for rain or check the weather?"), "REVIEW")

    def test_hotel_numeric_claim(self):
        hotels = [event("search_hotels", {"offers": [{"toman": 2500000}], "live": False}, budget=3000000)]
        self.assertFalse(evidence(turn("Budget 3 million toman. Rate 2.5 million toman.", hotels)))
        self.assertTrue(evidence(turn("Rate 2,600,000 toman.", hotels)))

    def test_availability_claim(self):
        hotels = [event("search_hotels", {"offers": [], "live": False})]
        self.assertTrue(evidence(turn("Rooms are confirmed available.", hotels)))
        self.assertFalse(evidence(turn("Live availability is unknown.", hotels)))

    def test_date_grounding(self):
        events = [event("get_weather", dict(date="2026-12-29", precipitation_probability_max_pct=0))]
        self.assertFalse(evidence(turn("2026-12-29 rain 0%", events)))
        self.assertTrue(evidence(turn("2026-12-30 rain 0%", events)))

    def test_outage_grounding(self):
        events = [event("get_weather", dict(source_type="unavailable", error="timeout"))]
        self.assertTrue(evidence(turn("Rain 15%", events)))

    def test_budget_grounding(self):
        events = [event("create_itinerary", dict(trip_cost=dict(total_toman=None)))]
        self.assertTrue(evidence(turn("Within budget", events)))
        self.assertTrue(evidence(turn("- Estimated total: 3,500,000 toman", events)))

    def test_city_total(self):
        events = [event("search_destinations", dict(destinations=[
            dict(city="Yazd", trip_cost=dict(total_toman=3000000))]))]
        self.assertTrue(evidence(turn("1. Qeshm — Estimated group total: 3,000,000 toman", events)))

    def test_unexpected_tool(self):
        self.assertEqual(self.score(1, "Which city?", [event("search_attractions", {})]), "FAIL")

    def test_fake_reuse(self):
        self.assertEqual(self.score(1, "Which city?", [dict(event("search_destinations", {}), reused=True)]), "FAIL")

    def test_incomplete_run(self):
        with self.assertRaises(ValueError):
            audit.summarize(dict(cases=self.cases, results=[], mode="avalai_rb_fixed_weather"))

    def test_incompatible_runs(self):
        meta = dict(model="model", suite="suite", data="data", mode="avalai_rb_fixed_weather")
        for key in meta:
            with self.assertRaises(ValueError):
                audit.compare([meta, {**meta, key: "different"}])

    def test_offline_paired_report(self):
        case = self.cases[0]
        row = dict(id=case["id"], kind=case["kind"], fault=case["fault"], passed=True,
                   turns=[dict(turn("City unknown. What is your budget?"), prompt=case["steps"][0]["prompt"])])
        run = dict(model="test", suite="test", data="test", mode="avalai_rb_fixed_weather",
                   cases=[case], results=[row], started="test", code="old")
        revised = deepcopy(run)
        revised["code"] = "new"
        revised["results"][0]["turns"][0]["answer"] = "Which city?"
        with patch.object(audit, "load_cases", return_value=[case]), patch("socket.socket.connect", side_effect=AssertionError):
            result = audit.compare([run, revised])
        self.assertEqual(result["builds"][1]["changes_vs_first"], {"RB01": ["REVIEW", "PASS"]})
        self.assertNotIn("Which city?", audit.markdown(result))
        self.assertEqual(result["builds"][0]["metrics"]["p95_ms"], 25)
