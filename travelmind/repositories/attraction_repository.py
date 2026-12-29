"""Read-only repository for attraction metadata used by itinerary planning."""
from __future__ import annotations


def find_places(
    db,
    city: str,
    category: str | None = None,
    month: int | None = None,
    verified_only: bool = False,
    limit: int = 50,
):
    """Find attractions by city/category and optionally seasonal suitability.

    `month` is 1..12. best_months is a comma-separated month list. A NULL
    best_months means unknown, not unsuitable. Results expose verification
    status and nullable planning fields so callers can avoid fabricated detail.
    """
    if not isinstance(city, str) or not city.strip():
        raise ValueError("city is required")
    if category is not None and (not isinstance(category, str) or not category.strip()):
        raise ValueError("category must be a non-empty string or None")
    if month is not None and (type(month) is not int or not 1 <= month <= 12):
        raise ValueError("month must be between 1 and 12")
    if type(verified_only) is not bool:
        raise ValueError("verified_only must be boolean")
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("limit must be between 1 and 200")

    normalized = city.strip().casefold()
    city_row = db.execute(
        "SELECT slug FROM cities WHERE lower(slug)=? OR lower(name)=?",
        (normalized, normalized),
    ).fetchone()
    if not city_row:
        return []
    slug = city_row[0]

    clauses = ["p.city = ?"]
    params = [slug]
    if category and category.casefold() != "all":
        clauses.append("lower(p.category) = ?")
        params.append(category.casefold())
    if verified_only:
        clauses.append("COALESCE(d.verification_status, 'pending') = 'verified'")

    sql = f"""
        SELECT
            p.city, p.name, p.category,
            d.latitude, d.longitude, d.visit_duration_min,
            d.opening_hours, d.estimated_fee_toman, d.best_months,
            d.difficulty, d.source_url,
            COALESCE(d.verification_status, 'pending') AS verification_status,
            d.source_note,
            CASE
                WHEN ? IS NULL OR d.best_months IS NULL OR d.best_months = ''
                    THEN NULL
                WHEN instr(',' || d.best_months || ',', ',' || CAST(? AS TEXT) || ',') > 0
                    THEN 1
                ELSE 0
            END AS seasonal_match
        FROM places p
        LEFT JOIN place_details d ON d.city = p.city AND d.name = p.name
        WHERE {' AND '.join(clauses)}
        ORDER BY
            CASE COALESCE(d.verification_status, 'pending')
                WHEN 'verified' THEN 0
                WHEN 'needs_review' THEN 1
                WHEN 'pending' THEN 2
                ELSE 3
            END,
            p.category, p.name
        LIMIT ?
    """
    rows = db.execute(sql, [month, month, *params, limit]).fetchall()
    columns = [c[0] for c in db.execute(sql, [month, month, *params, limit]).description]
    return [dict(zip(columns, row)) for row in rows]
