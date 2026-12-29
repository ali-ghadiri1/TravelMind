"""Render Open-Meteo daily summaries using the provider's WMO code table."""
import csv
import re
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def _city_labels():
    """Use the same English slugs as the local city catalog."""
    path = Path(__file__).resolve().parents[1] / "data" / "cities.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return {row["name"]: row["slug"].title() for row in csv.DictReader(stream)}



CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Rime fog", 51: "Light drizzle", 53: "Moderate drizzle",
    55: "Dense drizzle", 56: "Light freezing drizzle", 57: "Dense freezing drizzle",
    61: "Light rain", 63: "Moderate rain", 65: "Heavy rain",
    66: "Light freezing rain", 67: "Heavy freezing rain", 71: "Light snow",
    73: "Moderate snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Light rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    85: "Light snow showers", 86: "Heavy snow showers", 95: "Thunderstorm",
    96: "Thunderstorm with light hail", 99: "Thunderstorm with heavy hail",
}
CREDIT = "Weather data by Open-Meteo.com (CC BY 4.0)."
FOOTER = re.compile(r"Weather data by Open-Meteo(?:\.com)?(?: *\(CC BY 4\.0\))?\.?", re.I)


def condition(code):
    return CODES.get(code) if type(code) is int else None


def summary(data):
    parts = [data["condition"]] if data.get("condition") else []
    for field, label, unit in [
        ("temperature_min_c", "low", "°C"), ("temperature_max_c", "high", "°C"),
        ("precipitation_probability_max_pct", "peak precipitation probability", "%"),
        ("wind_speed_max_kmh", "max wind", " km/h"),
    ]:
        value = data.get(field)
        if value is not None:
            parts.append(f"{label} {value}{unit}")
    city = _city_labels().get(data["city"], data["city"])
    return f"{city} forecast for {data['date']} — " + ", ".join(parts) + "."


# Remove only standalone forecast recaps. Keep sentences that combine facts
# and recommendations so that useful advice is never intentionally truncated.
ACTION = re.compile(
    r"\b(bring|pack|take|wear|carry|dress|layer|avoid|visit|plan|consider|"
    r"recommend|suggest|should|advisable|advised|wise|need|worth|better|"
    r"best|comfortable|ideal|suitable|prefer|choose|stay|opt)\b", re.I)
REPORT = re.compile(
    r"^(?:the weather\b|the forecast\b|expect\b|it (?:will|is|should)\b|"
    r"(?:the )?temperatures?\b|(?:the )?(?:high|low)\b|skies\b|"
    r"(?:in )?shiraz\b|tomorrow\b|today\b)", re.I)


def advice_only(text, forecasts):
    conditions = {d.get("condition", "").casefold() for d in forecasts if d.get("condition")}
    kept = []
    for line in text.splitlines():
        parts = re.split(r"(?<=[.!?])\s+", line.strip())
        for part in parts:
            if not part:
                continue
            repeated = (any(c in part.casefold() for c in conditions)
                        or re.search(r"\d\s*(?:°[CF]|km/h|%)", part, re.I))
            if repeated and not ACTION.search(part) and (
                    REPORT.match(part) or part.rstrip(".!").casefold() in conditions):
                continue
            kept.append(part)
    return " ".join(kept)


def render(answer, trace):
    forecasts = {}
    for name, _, result in trace:
        if name == "get_weather" and result.get("source_type") == "live_api" and "error" not in result:
            forecasts[result["city"], result["date"]] = result
    clean = FOOTER.sub("", answer).strip()
    if not forecasts:
        return clean.removeprefix("[FORECAST]").removeprefix("[ADVICE]").strip() or "No forecast was retrieved."
    # The model can keep travel advice separate from the factual forecast.
    cards = [summary(item) for item in forecasts.values()]
    extra = clean.removeprefix("[FORECAST]").removeprefix("[ADVICE]").strip()
    if len(forecasts) == 1 and all(n == "get_weather" for n, _, _ in trace):
        if clean.startswith("[ADVICE]") or ACTION.search(extra):
            extra = advice_only(extra, forecasts.values())
        else:
            extra = ""
    if extra:
        cards.append(extra)
    return "\n\n".join(cards + [CREDIT])
