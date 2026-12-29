"""Reorder fixed sightseeing selections by within-day great-circle distance."""
from itertools import pairwise
from math import asin, cos, isfinite, radians, sin, sqrt


def _valid(point):
    return all(type(x) in (float, int) and abs(x) <= bound and isfinite(x)
               for x, bound in zip(point, (90, 180), strict=True))


def haversine_km(a, b):
    """Spherical distance for two (latitude, longitude) pairs in degrees."""
    if not _valid(a) or not _valid(b):
        raise ValueError("Invalid coordinates")
    lat1, lon1 = map(radians, a)
    lat2, lon2 = map(radians, b)
    h = (sin((lat2 - lat1) / 2) ** 2
         + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371.0088 * asin(sqrt(min(1.0, max(0.0, h))))


def arrange_visits(rows, days):
    """Return day groups and audit metrics. Never replace a tie or a shorter baseline."""
    if type(days) is not int or not 1 <= days <= 14:
        raise ValueError("days must be between 1 and 14")
    indices = range(len(rows))
    baseline = [list(indices[d::days]) for d in range(days)]
    points = [(r.get("latitude"), r.get("longitude")) for r in rows]
    missing = sum(not _valid(p) for p in points)
    report = dict(metric="within_day_great_circle_km", missing_points=missing,
                  before_km=None, after_km=None, reduction_pct=None)

    def finish(groups, status):
        return [[rows[i] for i in group] for group in groups], dict(report, status=status)

    if missing:
        return finish(baseline, "missing_coordinates")
    if len(rows) <= days:
        return finish(baseline, "no_legs")

    distances = [[haversine_km(a, b) for b in points] for a in points]

    def score(groups):
        return sum(distances[i][j] for group in groups for i, j in pairwise(group))

    best = baseline
    start = best_cost = score(baseline)
    # Try every starting stop. Later days start at the highest-ranked
    # unused stop. Original selection index breaks equal-distance ties.
    for seed in indices:
        unused = set(indices)
        groups = []
        for d, original in enumerate(baseline):
            group = [seed if d == 0 else min(unused)]
            unused.remove(group[0])
            while len(group) < len(original):
                last = group[-1]
                nxt = min(unused, key=lambda i: (distances[last][i], i))
                unused.remove(nxt)
                group.append(nxt)
            groups.append(group)
        cost = score(groups)
        if cost < best_cost - 1e-9:
            best, best_cost = groups, cost
    report.update(before_km=round(start, 6), after_km=round(best_cost, 6),
                  reduction_pct=round(100 * (start - best_cost) / start, 2) if start else None)
    return finish(best, "improved" if best is not baseline else "unchanged")
