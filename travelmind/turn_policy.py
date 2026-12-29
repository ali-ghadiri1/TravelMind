"""Conservative English turn rules for explicit constraints and repeated reads."""
import re

ROOM = re.compile(r"\b(hotels?|rooms?|accommodation|lodging)\b", re.I)
WHOLE = re.compile(
    r"\b(?:entire|whole|full|total|overall)\s+(?:trip|holiday|vacation|journey|stay)\b"
    r"|\b(?:trip|vacation|holiday)\s+budget\b", re.I)
ROOM_LIMIT = re.compile(
    r"\b(?:nightly|per night|a night|room budget|hotel budget|room cap|hotel cap)\b"
    r"|\b\d[\d,.]*(?:\s+million)?(?:\s+tomans?)?\s+(?:for|on) (?:the |a )?(?:room|hotel)\b", re.I)
UNKNOWN_DATE = re.compile(
    r"\b(?:no (?:exact |fixed |specific )?(?:start )?dates?|dates? (?:are |is )?(?:unknown|undecided|not set|flexible))\b"
    r"|\b(?:haven't|have not|hasn't|has not|not yet) (?:yet )?(?:chosen|picked|decided|set|fixed)"
    r"(?: on)? (?:the |a |my |our )?(?:exact |start )?dates?\b", re.I)
NO_PRICE = re.compile(
    r"\b(?:without|skip|omit|exclude|no) (?:the |any )?(?:pricing|prices?|costs?|budget|cost breakdown)\b"
    r"|\b(?:do not|don't) (?:include|show|calculate|estimate) (?:the )?(?:costs?|prices?|pricing|budget)\b", re.I)
FRESH = re.compile(r"\b(?:new|fresh)\b.{0,38}\b(?:plan|trip|itinerary|vacation)\b|\b(?:forget that trip|start over)\b", re.I)


# Match only explicit, same-clause contradictions. Separate billing is valid.
_BREAKFAST_CONFLICT = re.compile(
    r"\bbreakfast (?:is |must be )?(?:required|mandatory|included)\s*,?\s*"
    r"(?:and|but|yet) (?:it )?(?:must (?:also )?be |is |should be )?"
    r"(?:excluded|omitted)(?=\s*(?:[.?!;]|$))"
    r"|\b(?:include|require) (?:and|but|yet) (?:also )?(?:exclude|omit) breakfast"
    r"(?=\s*(?:[.?!;]|$))", re.I)


def clarification(text):
    """Ask before any tool when the user explicitly flags a missing prerequisite."""
    text = " ".join(text.replace("’", "'").split())
    if _BREAKFAST_CONFLICT.search(text):
        return "Should I require breakfast or exclude it from the search?"
    if (ROOM.search(text) and WHOLE.search(text) and not ROOM_LIMIT.search(text)
            and not re.search(r"\b(itinerary|sightseeing|cost breakdown|destinations?)\b", text, re.I)):
        return "What is your maximum room budget per night in toman, separate from the whole trip budget?"
    if (UNKNOWN_DATE.search(text) and re.search(r"\b(weather|forecast|rain)\b", text, re.I)
            and not re.search(r"\b(?:today|tomorrow|without weather|ignore weather|skip weather)\b|\d{4}-\d\d-\d\d", text, re.I)):
        return "What exact start date should I use for the forecast? Please use YYYY-MM-DD."
    return None


def pricing_policy(text, changes):
    """A fresh, explicitly unpriced request must not inherit pricing inputs."""
    text = text.replace("’", "'")
    if FRESH.search(text) and NO_PRICE.search(text):
        return dict(changes, new_trip=True, guests=0, origin="", budget=0)
    return changes


# High-confidence English programming requests only. Leave travel and mixed
# prompts to the existing agent, including hotel sorting and conference trips.
_CODE_REQUEST = re.compile(
    r"\b(?:write|implement|debug|fix|generate|explain|create|build|solve|show me)\b"
    r"[^.!?]{0,90}\b(?:algorithms?|pseudocode|source code|"
    r"(?:python|java|javascript|typescript|ruby|rust|sql)\s+"
    r"(?:program|code|function|script|class|query|assignment|homework)|"
    r"(?:programming|coding) (?:assignment|homework|exercise)|"
    r"(?:merge|bubble|quick|insertion|selection) ?sort)\b", re.I)
_TRAVEL_CONTEXT = re.compile(
    r"\b(?:travell?ing|travel|trips?|flights?|hotels?|rooms?|accommodation|"
    r"itinerar(?:y|ies)|tourism|tourists?|destinations?|sightseeing|weather|"
    r"forecast|attractions?|bookings?|journey|visits?|visiting|lodging|"
    r"museum|airport|tickets?|train|stays?|tours?|hostels?|restaurants?)\b", re.I)


def outside_scope(text):
    """Recognize standalone coding requests without matching a case ID or exact prompt."""
    normalized = " ".join(text.split())
    return bool(_CODE_REQUEST.search(normalized) and not _TRAVEL_CONTEXT.search(normalized))
