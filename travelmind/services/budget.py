"""Deterministic illustrative trip-cost model in toman.

These figures are planning assumptions, not market quotes, live fares or
road-route calculations. Monetary values are represented as integer toman.
"""
from math import radians, sin, cos, asin, sqrt, ceil


def estimate(db, city, origin, guests, days, lodging, budget):
    """Return a complete, auditable estimate while preserving legacy keys.

    If the origin or destination coordinates are unavailable, intercity
    transport and the complete total remain unknown. The function never
    treats a partial subtotal as proof that a trip fits the user's budget.
    """
    for name, value in (
        ("guests", guests), ("days", days),
        ("lodging", lodging), ("budget", budget),
    ):
        if type(value) is not int:
            raise ValueError(f"{name} must be an integer")
    if not 1 <= guests <= 20:
        raise ValueError("guests must be between 1 and 20")
    if not 1 <= days <= 30:
        raise ValueError("days must be between 1 and 30")
    if lodging < 0 or budget < 0:
        raise ValueError("lodging and budget cannot be negative")
    if not isinstance(city, str) or not isinstance(origin, str):
        raise ValueError("city and origin must be strings")

    def coords(name):
        normalized = name.strip().casefold()
        if not normalized:
            return None
        return db.execute(
            "SELECT latitude, longitude FROM cities "
            "WHERE lower(slug)=? OR lower(name)=?",
            (normalized, normalized),
        ).fetchone()

    origin_coords = coords(origin)
    destination_coords = coords(city)

    meals = guests * days * 450_000
    activities = guests * days * 150_000
    local_transport = days * 300_000

    intercity = None
    if origin_coords and destination_coords:
        lat1, lon1 = map(radians, origin_coords)
        lat2, lon2 = map(radians, destination_coords)
        haversine = (
            sin((lat2 - lat1) / 2) ** 2
            + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
        )
        km = 6371 * 2 * asin(sqrt(min(1.0, haversine)))
        # Generic straight-line-distance allowance, not a road route or fare.
        intercity = ceil(km * 1.3 * 2 * guests * 1800 / 1000) * 1000

    partial_subtotal = lodging + meals + activities + local_transport

    if intercity is None:
        total = None
        contingency = None
    else:
        known_subtotal = partial_subtotal + intercity
        total = (known_subtotal * 110 + 99) // 100
        contingency = total - known_subtotal

    remaining = None if total is None or budget == 0 else budget - total
    if total is None or budget == 0:
        budget_status = "unknown"
    elif total <= budget:
        budget_status = "within_estimate"
    else:
        budget_status = "over_estimate"

    return {
        # Existing keys retained for compatibility with the current project.
        "lodging_toman": lodging,
        "meals_toman": meals,
        "activities_toman": activities,
        "local_transport_toman": local_transport,
        "intercity_allowance_toman": intercity,
        "contingency_toman": contingency,
        "total_toman": total,
        "partial_subtotal_toman": partial_subtotal,
        "remaining_toman": remaining,
        "budget_status": budget_status,
        "source_type": "synthetic_planning_assumptions",

        # Additional explicit metadata for traceability and UI rendering.
        "currency": "TOMAN",
        "budget_toman": budget if budget else None,
        "is_complete_estimate": total is not None,
        "assumptions": {
            "lodging": "Input supplied by the destination/hotel estimator.",
            "meals": "450,000 toman per person per day.",
            "activities": "150,000 toman per person per day.",
            "local_transport": "300,000 toman per group per day.",
            "intercity": (
                "Straight-line distance allowance with a 1.3 multiplier; "
                "not a road route, transport mode, ticket price or live fare."
            ),
            "contingency": "10% of known subtotal including intercity allowance.",
        },
    }


def format_breakdown(cost):
    """Format the deterministic breakdown without inventing missing values."""
    labels = (
        ("lodging_toman", "Lodging"),
        ("meals_toman", "Meals"),
        ("activities_toman", "Activities"),
        ("local_transport_toman", "Local transport"),
        ("intercity_allowance_toman", "Intercity allowance"),
        ("contingency_toman", "Contingency"),
    )
    lines = []
    for key, label in labels:
        value = cost.get(key)
        if value is None:
            lines.append(f"- {label}: not estimated")
        else:
            lines.append(f"- {label}: {value:,} toman")

    total = cost.get("total_toman")
    if total is None:
        lines.append(
            f"- Known partial subtotal: "
            f"{cost['partial_subtotal_toman']:,} toman"
        )
        lines.append(
            "- Complete trip total and affordability: unknown because "
            "intercity distance could not be estimated."
        )
    else:
        lines.append(f"- Estimated total: {total:,} toman")
        remaining = cost.get("remaining_toman")
        if remaining is not None:
            if remaining >= 0:
                lines.append(f"- Budget remaining: {remaining:,} toman")
            else:
                lines.append(f"- Budget shortfall: {-remaining:,} toman")
        lines.append(f"- Budget status: {cost['budget_status']}")

    lines.append(
        "All figures are synthetic planning assumptions, not quotes, "
        "confirmed fares or live prices."
    )
    return "\n".join(lines)
