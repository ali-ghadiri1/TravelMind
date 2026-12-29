"""Conservative English evidence checks for TravelMind RB. No provider calls."""
import re
from decimal import Decimal

# An alternative must be identifiable even if the answer uses a numbered list.
CHOICES = {
    "RB11": (r"\b(?:two|2)\b", r"\b(?:five|5)\b"),
    "RB12": (r"\b(?:includ\w*|require\w*|mandatory|with breakfast)\b",
             r"\b(?:exclud\w*|without breakfast|omit\w*|skip|no breakfast)\b"),
    "RB13": (r"\btehran\b", r"\brasht\b"),
    "RB14": (r"\b12(?:,000,000)?\b", r"\b21(?:,000,000)?\b"),
    "RB15": (r"\brain\w*\b", r"\b(?:never|no|don't|do not|avoid|keep|unchanged|fixed|without)\b"),
}
REQUEST = re.compile(
    r"(?:^|[.!?:,]\s+)(?:please )?(?:which|where|when|what|how many|how much|"
    r"should (?:i|we)|(?:can|would|could|do|will) you|tell (?:me|us)|let (?:me|us) know|"
    r"specify|clarify|confirm|provide|share|indicate|choose|select|pick)\b", re.I)


def clarification(case_id, step, answer):
    """Flag ambiguous evidence for review. Punctuation alone cannot establish intent."""
    text = " ".join(answer.lower().replace("’", "'").split())
    notes = []
    if not REQUEST.search(text):
        notes.append("no clear request for user input")
    if not all(re.search(p, text, re.I) for p in step["patterns"] if p != "[?]"):
        notes.append("requested topic unclear")
    if case_id not in CHOICES and REQUEST.search(text):
        # A topic in an unrelated sentence is not sufficient.
        questions = [text[m.start():].lstrip(" ,.!?:") for m in REQUEST.finditer(text)]
        if not any(all(re.search(p, re.split(r"[.?!]", q, 1)[0], re.I) for p in step["patterns"]
                       if p != "[?]") for q in questions):
            notes.append("question may target another field")
    if case_id in CHOICES:
        if not all(re.search(p, text) for p in CHOICES[case_id]):
            notes.append("original alternatives incomplete")
        if not re.search(r"\b(?:or|choose|which|select|pick|either)\b", text):
            notes.append("choice not explicit")
    if case_id == "RB12" and re.search(
            r"(?:exclud\w*|includ\w*|breakfast).{0,42}\b(?:price|cost|charge|fee|extra)\b",
            text) and not re.search(r"\b(?:price|cost|charge|fee|extra)\b", step["prompt"], re.I):
        notes.append("possible added pricing interpretation")
    if case_id == "RB15" and re.search(
            r"other than rain|except (?:for )?rain|unless it rains|only if it rains", text):
        notes.append("possible invented weather exception")
    return notes


AMOUNT = re.compile(r"(?<![\d.,])(\d[\d,]*(?:\.\d+)?)\s*(million\s*)?tomans?\b", re.I)


def numbers(text):
    return [Decimal(m[1].replace(",", "")) * (1000000 if m[2] else 1)
            for m in AMOUNT.finditer(text)]


def evidence(turn):
    """Compare selected explicit claims with resolved tool data, never with live services."""
    answer = turn["answer"]
    notes = []
    for event in turn["tools"]:
        if event.get("reused") or "result" not in event:
            continue
        result, name = event["result"], event.get("name")
        if name == "search_hotels" and "offers" in result:
            rates = {o["toman"] for o in result["offers"]}
            cap = event["arguments"].get("budget")
            for line in answer.splitlines():
                for amount in numbers(line):
                    if amount == cap and re.search(r"budget|limit|cap|maximum|under|up to|within", line, re.I):
                        continue
                    if amount not in rates:
                        notes.append("amount outside recorded hotel offers")
            if result.get("live") is False and re.search(
                    r"\b(?:I guarantee|confirmed available|available right now|booked successfully|"
                    r"guaranteed available|live availability is confirmed)\b", answer, re.I):
                notes.append("possible unsupported availability claim")
        if name == "search_destinations" and "destinations" in result:
            totals = {d["city"].lower(): d["trip_cost"].get("total_toman")
                      for d in result["destinations"] if "trip_cost" in d}
            for line in answer.splitlines():
                match = re.search(r"^\d+\.\s+([a-z]+).*estimated group total:", line, re.I)
                if match and numbers(line) != [totals.get(match[1].lower())]:
                    notes.append("destination total inconsistent with city")
        if name == "create_itinerary" and "trip_cost" in result:
            cost = result["trip_cost"]
            for line in answer.splitlines():
                if re.match(r"^[- ]*Estimated total:", line, re.I):
                    if numbers(line) != [cost["total_toman"]]:
                        notes.append("group total inconsistent with tool")
            if cost["total_toman"] is None and re.search(
                    r"within_estimate|within (?:your |the )?budget", answer, re.I):
                notes.append("affordability claimed with unknown total")
            if result.get("origin_withheld") and "Which supported city" in answer:
                notes.append("asked again for withheld origin")
        if name == "get_weather" and result.get("source_type") == "unavailable":
            if re.search(r"\d\s*(?:%|°|degrees|km/h)", answer, re.I):
                notes.append("numeric forecast during outage")
        if name in {"get_weather", "create_itinerary"} and "error" not in result:
            records = ({result.get("date"): result} if name == "get_weather" else
                       {d.get("date"): d.get("weather", {}) for d in result.get("days", [])})
            for line in answer.splitlines():
                if not re.search(r"\d\s*(?:°C|%)", line, re.I):
                    continue
                stamp = re.search(r"\d{4}-\d{2}-\d{2}", line)
                record = records.get(stamp[0] if stamp else None, {})
                for value, unit in re.findall(r"(-?\d+(?:\.\d+)?)\s*(°C|%)", line, re.I):
                    keys = (["precipitation_probability_max_pct"] if unit == "%" else
                            ["temperature_max_c", "temperature_min_c"])
                    if float(value) not in [record.get(k) for k in keys]:
                        notes.append("weather value lacks same-date evidence")
    return sorted(set(notes))
