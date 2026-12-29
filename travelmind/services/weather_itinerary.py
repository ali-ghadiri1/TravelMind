"""Optional weather ordering of intact, equal-size sightseeing groups."""
from datetime import date, timedelta
from math import isfinite

from ..providers.open_meteo import WeatherUnavailable

OUTDOOR = {"garden", "nature", "mountain"}


def exposure(stops):
    return sum(s["category"] in OUTDOOR for s in stops)


def penalty(data):
    """Editorial discomfort score, not a weather warning."""
    rain = data.get("precipitation_probability_max_pct")
    high = data.get("temperature_max_c")
    if not all(type(v) in (int, float) and isfinite(v) for v in (rain, high)):
        return None
    if not (0 <= rain <= 100 and -80 <= high <= 65):
        return None
    return rain + 3 * max(0, 10 - high, high - 30)


def apply_weather(plan, start_date, provider):
    """Annotate a fresh plan in place. Undated plans and free days stay fixed."""
    if not start_date:
        return plan
    start = date.fromisoformat(start_date)
    for i, day in enumerate(plan["days"]):
        day["date"] = (start + timedelta(days=i)).isoformat()
    active = [d for d in plan["days"] if d["stops"]]
    if provider is None or not active:
        return plan
    try:
        forecasts = provider.forecast_many(plan["city"], [d["date"] for d in active])
    except WeatherUnavailable:
        forecasts = {}
    buckets = {}
    used = 0
    for day in active:
        data = forecasts.get(day["date"], {})
        score = penalty(data)
        if score is None or data.get("date") != day["date"]:
            continue
        used += 1
        day["weather"] = {k: data.get(k) for k in (
            "temperature_max_c", "precipitation_probability_max_pct", "fetched_at", "cache")}
        buckets.setdefault(len(day["stops"]), []).append((score, day))
    changed = False
    for entries in buckets.values():
        # Largest strict improvement first. Equal gains keep calendar order.
        while True:
            gain = 0
            swap = None
            for i, (left_score, left) in enumerate(entries):
                for right_score, right in entries[i + 1:]:
                    delta = ((left_score - right_score)
                             * (exposure(left["stops"]) - exposure(right["stops"])))
                    if delta > gain:
                        gain, swap = delta, (left, right)
            if not swap:
                break
            a, b = swap
            a["stops"], b["stops"] = b["stops"], a["stops"]
            changed = True
    plan["weather_summary"] = dict(usable_days=used, active_days=len(active),
                                   reordered=changed, provider="Open-Meteo")
    return plan
