"""Deterministic synthetic hotel market for demos and repeatable evaluation.

This is not a live inventory or pricing feed. It derives simulated offers from
reviewed historical room-price observations and labels every generated value.
"""
import hashlib
import random
from datetime import date


def _stable_rng(hotel_id: int, room: str, arrival: str) -> random.Random:
    token = f"{hotel_id}|{room}|{arrival}".encode("utf-8")
    seed = int.from_bytes(hashlib.sha256(token).digest()[:8], "big")
    return random.Random(seed)


def _season_factor(day: date) -> float:
    if (day.month == 3 and day.day >= 20) or (day.month == 4 and day.day <= 3):
        return 1.30  # simulated Nowruz peak
    if day.month in (3, 4, 5):
        return 1.08
    if day.month in (6, 7, 8):
        return 0.94
    if day.month in (9, 10, 11):
        return 1.00
    return 0.96


def simulated_offers(db, city: str, guests: int, budget: int, arrival: str,
                     breakfast: bool = False) -> list[dict]:
    """Generate one deterministic simulated offer per property for a date."""
    day = date.fromisoformat(arrival)
    rows = db.execute("""
        SELECT h.id, h.name, o.room, o.capacity, o.toman, o.observed, o.url
        FROM hotels h JOIN cities c ON c.slug=h.city
        JOIN observations o ON o.hotel_id=h.id
        WHERE c.name=? AND o.capacity>=?
          AND o.status IN ('breakfast','room_only')
          AND (?=0 OR o.status='breakfast')
        ORDER BY h.name, o.toman, o.capacity, o.room
    """, (city, guests, int(breakfast))).fetchall()

    cheapest = {}
    for hotel_id, hotel, room, capacity, base_price, observed, source_url in rows:
        cheapest.setdefault(hotel_id, (hotel, room, capacity, base_price, observed, source_url))

    offers = []
    for hotel_id, (hotel, room, capacity, base_price, observed, source_url) in cheapest.items():
        rng = _stable_rng(hotel_id, room, arrival)
        weekend_factor = 1.12 if day.weekday() in (3, 4) else 1.0  # Iran: Thu/Fri
        demand_factor = rng.uniform(0.94, 1.10)
        price = int(round(base_price * _season_factor(day) * weekend_factor * demand_factor / 10000) * 10000)
        rooms_left = rng.randint(0, 5)
        if price <= budget and rooms_left > 0:
            offers.append({
                "hotel": hotel,
                "room": room,
                "capacity": capacity,
                "toman": price,
                "base_toman": base_price,
                "simulated_rooms_left": rooms_left,
                "source_type": "simulated",
                "base_source_type": "historical_observation",
                "base_observed_at": observed,
                "generated_for": arrival,
                "source_url": source_url,
                "availability_is_simulated": True,
            })
    for slug, hotel, room, capacity, base_price in db.execute("""
        SELECT s.city,s.property,s.room,s.capacity,s.base_toman FROM simulated_rooms s
        JOIN cities c ON c.slug=s.city WHERE c.name=? AND s.capacity>=? AND (?=0 OR s.breakfast=1)
        """, (city,guests,int(breakfast))):
        rng = _stable_rng(slug+hotel,room,arrival)
        price = round(base_price*_season_factor(day)*(1.12 if day.weekday() in (3,4) else 1)*rng.uniform(.94,1.10)/10000)*10000
        left=rng.randint(0,5)
        if price<=budget and left:
            offers.append(dict(hotel=hotel,room=room,capacity=capacity,toman=price,
                simulated_rooms_left=left,source_type="simulated",base_source_type="fictional_demo",
                generated_for=arrival,availability_is_simulated=True,property_is_fictional=True))
    return sorted(offers, key=lambda item: (item["toman"], item["hotel"]))
