"""Deterministic, day-level sightseeing drafts for TravelMind."""
from travelmind.repositories.attraction_repository import find_places
from .routing import arrange_visits

_CAPACITY = {"relaxed": 1, "balanced": 2, "packed": 3}
_LABELS = {
    "آرامگاه حافظ": "Tomb of Hafez", "ارگ کریم‌خان": "Karim Khan Citadel",
    "باغ ارم": "Eram Garden", "باغ نارنجستان قوام": "Narenjestan Qavam Garden",
    "حمام وکیل": "Vakil Bath", "خانه زینت‌الملک": "Zinat al-Molk House",
    "دروازه قرآن": "Quran Gate", "مسجد نصیرالملک": "Nasir al-Mulk Mosque",
    "مسجد وکیل": "Vakil Mosque", "موزه پارس": "Pars Museum",
}


def create_itinerary(db, city, days, *, category=None, month=None,
                     pace="balanced", verified_only=False):
    """Build a JSON-compatible outline. Category is a strict catalog filter."""
    if type(days) is not int or not 1 <= days <= 14:
        raise ValueError("days must be an integer from 1 to 14")
    if not isinstance(pace, str) or pace not in _CAPACITY:
        raise ValueError("pace must be relaxed, balanced or packed")
    if isinstance(category, str):
        category = category.strip().casefold()
    rows = find_places(db, city, category=category, month=month,
                       verified_only=verified_only, limit=200)
    key = city.strip().casefold()
    record = db.execute("SELECT slug FROM cities WHERE lower(slug)=? OR lower(name)=?",
                        (key, key)).fetchone()
    if not record:
        raise ValueError("Unknown city in the TravelMind catalog")

    # Trust seasonal data only after review. A non-preferred month is
    # a ranking signal, never proof that a place is closed.
    def priority(row):
        verified = row["verification_status"] == "verified"
        season = row["seasonal_match"] if verified else None
        return (not verified, {1: 0, None: 1, 0: 2}[season], row["name"])

    candidates = [r for r in rows if r["verification_status"] in ("verified", "pending")]
    selected = sorted(candidates, key=priority)[:days * _CAPACITY[pace]]
    schedule = [{"day": i + 1, "stops": []} for i in range(days)]
    groups, routing = arrange_visits(selected, days)
    for day, group in zip(schedule, groups, strict=True):
        for row in group:
            verified = row["verification_status"] == "verified"
            day["stops"].append({
                "name": _LABELS.get(row["name"], row["name"]),
                "category": row["category"],
                "verification_status": row["verification_status"],
                "seasonal_match": row["seasonal_match"] if verified else None,
            })
    note = "Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting."
    if routing["status"] == "improved":
        note += " Stops grouped by straight-line distance, without road or travel-time estimates."
    elif routing["status"] == "missing_coordinates" and len(selected) > days:
        note += " Missing coordinates. Original order retained."
    covered = sum(bool(day["stops"]) for day in schedule)
    return {
        "city": record[0], "month": month, "pace": pace, "category": category,
        "verified_only": verified_only, "days": schedule,
        "coverage": "empty" if not covered else "partial" if covered < days else "all_days",
        "free_days": [d["day"] for d in schedule if not d["stops"]],
        "routing": routing,
        "notice": note + (" Free days indicate insufficient matching places in the catalog."
                          if covered < days else ""),
    }
