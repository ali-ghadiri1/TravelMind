"""Open-Meteo forecast adapter (free API for non-commercial use)."""
import json
from math import isfinite
from ..dates import iran_today
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE_URL = "https://api.open-meteo.com/v1/forecast"
ATTRIBUTION = "Weather data by Open-Meteo.com"


class WeatherUnavailable(RuntimeError):
    """The requested forecast cannot currently be provided."""


class OpenMeteoProvider:
    def __init__(self, db, opener=urlopen, clock=iran_today, cache_ttl=10800):
        self.db = db
        self.opener = opener
        self.clock = clock
        self.cache_ttl = cache_ttl

    def forecast(self, city: str, travel_date: str) -> dict:
        try:
            requested = date.fromisoformat(travel_date)
        except (TypeError, ValueError):
            raise ValueError("travel_date must use YYYY-MM-DD format") from None

        today = self.clock()
        if requested < today:
            raise WeatherUnavailable("Weather forecasts are not available for past dates.")
        if requested > today + timedelta(days=15):
            raise WeatherUnavailable("Forecast is available only within the next 16 days.")

        result = self.forecast_many(city, [travel_date]).get(travel_date)
        if result is None:
            raise WeatherUnavailable("No forecast for the requested date.")
        return result

    def forecast_many(self, city, dates):
        """Map requested ISO dates to daily records, with at most one HTTP call."""
        today = self.clock()
        valid = sorted({d for d in dates if today <= date.fromisoformat(d)
                        <= today + timedelta(days=15)})
        if not valid:
            return {}
        row = self.db.execute(
            "SELECT name, latitude, longitude FROM cities WHERE lower(name)=lower(?) OR slug=?",
            (city, city.lower()),
        ).fetchone()
        if not row or row[1] is None or row[2] is None:
            raise WeatherUnavailable("Missing city coordinates.")
        key, lat, lon = row
        now = datetime.now(timezone.utc)
        results = {}
        for day in valid:
            cache = self.db.execute(
                "SELECT payload, fetched_at FROM weather_cache WHERE city=? AND travel_date=?",
                (key, day),
            ).fetchone()
            if cache:
                try:
                    age = (now - datetime.fromisoformat(cache[1])).total_seconds()
                    data = json.loads(cache[0])
                    if (0 <= age <= self.cache_ttl and isinstance(data, dict)
                            and data.get("date") == day and data.get("city") == key):
                        results[day] = dict(data, city=city, cache="hit")
                except (TypeError, ValueError):
                    pass
        missing = [d for d in valid if d not in results]
        if not missing:
            return results
        fields = {
            "temperature_max_c": "temperature_2m_max",
            "temperature_min_c": "temperature_2m_min",
            "precipitation_probability_max_pct": "precipitation_probability_max",
            "wind_speed_max_kmh": "wind_speed_10m_max",
            "weather_code": "weather_code",
        }
        query = urlencode(dict(latitude=lat, longitude=lon, daily=",".join(fields.values()),
                               timezone="auto", start_date=missing[0], end_date=missing[-1]))
        request = Request(f"{BASE_URL}?{query}", headers={"User-Agent": "TravelMind/0.8.2"})
        try:
            with self.opener(request, timeout=12) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (OSError, ValueError, TimeoutError) as exc:
            if results:
                return results
            raise WeatherUnavailable(f"Weather request failed: {type(exc).__name__}") from None
        daily = payload.get("daily") if isinstance(payload, dict) and not payload.get("error") else None
        times = daily.get("time") if isinstance(daily, dict) else None
        if not isinstance(times, list):
            return results
        for day in missing:
            if times.count(day) != 1:
                continue
            index = times.index(day)
            record = dict(city=key, date=day, source_type="live_api", provider="Open-Meteo",
                          fetched_at=now.isoformat(), attribution=ATTRIBUTION, cache="miss")
            for field, remote in fields.items():
                values = daily.get(remote)
                value = values[index] if isinstance(values, list) and index < len(values) else None
                record[field] = value if type(value) in (int, float) and isfinite(value) else None
            if all(record[k] is None for k in fields):
                continue
            self.db.execute(
                "INSERT OR REPLACE INTO weather_cache(city,travel_date,payload,fetched_at) VALUES(?,?,?,?)",
                (key, day, json.dumps(record), now.isoformat()),
            )
            results[day] = dict(record, city=city)
        self.db.commit()
        return results
