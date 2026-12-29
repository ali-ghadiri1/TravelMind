"""Calendar dates for Iranian destinations. Resolve only simple English requests."""
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TEHRAN = ZoneInfo("Asia/Tehran")
OFFSETS = {"today": 0, "tomorrow": 1, "day after tomorrow": 2, "yesterday": -1}
RELATIVE = re.compile(r"\b(day after tomorrow|tomorrow|today|yesterday)\b", re.I)
OTHER = re.compile(
    r"\d|\b(mon(day)?|tue(sday)?|wed(nesday)?|thu(rsday)?|fri(day)?|sat(urday)?|sun(day)?|"
    r"next|last|weekend|week|month|instead|not|except|after|before|from|until|"
    r"hotel|room|check.in|flight|leave|arrive|arriving|traveling|travelling)\b", re.I)


def iran_today():
    return datetime.now(TEHRAN).date()


def resolve_weather(text, suggested, today):
    if not isinstance(suggested, str):
        raise ValueError("Invalid date")
    text = " ".join(text.lower().split())
    matches = RELATIVE.findall(text)
    if len(matches) == 1 and not OTHER.search(RELATIVE.sub("", text)):
        # Recover an incorrect model-proposed ISO date in a single-date request.
        token = matches[0]
    else:
        token = suggested.lower().removeprefix("the ")
    if token in OFFSETS:
        return (today + timedelta(days=OFFSETS[token])).isoformat()
    return suggested
