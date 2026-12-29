# TravelMind 0.8.1 | Sightseeing distance evaluation

## Install and reproduce

Add travelmind/services/routing.py and replace travelmind/services/itinerary.py.
Add scripts/compare_routes.py and tests/test_routing.py. Restart chat.
No extra dependency, network call, database change or API key is required.

    python -m unittest discover -s tests -p 'test_routing.py' -v
    python -m unittest discover -s tests -q
    python scripts/compare_routes.py --city Shiraz --days 3 --pace packed
    python scripts/compare_routes.py --city Shiraz --days 2
    python scripts/compare_routes.py --city Masal --days 4

## Method

The previous round-robin assignment supplies the baseline. Selection, category,
verification flags, daily stop counts and free days remain fixed. The algorithm
can move selected attractions across days. It computes a Haversine distance
matrix on the sphere using radius 6371.0088 km. It tries every first stop,
then fills each day with nearest unused neighbors. Later days start with the
highest-ranked remaining attraction. Selection index resolves ties. A candidate
must beat the current best by more than 1e-9 km. This search is deterministic
and heuristic. It does not guarantee a global optimum. With n selected places
(up to 42), worst-case time is O(n^3) and storage is O(n^2).

Only consecutive stops on the same day contribute. There are no hotel legs,
returns, roads or transfers across days. Points can represent area centers.
No travel-time, safety, accessibility or cost conclusion follows from this metric.

## Snapshot results

| Scenario | Baseline km | Final km | Reduction |
|---|---:|---:|---:|
| Shiraz, 3 days, packed | 11.333 | 6.251 | 44.85% |
| Shiraz, 2 days, balanced | 4.680 | 4.680 | 0% |
| Masal, 4 days, balanced | unavailable | unavailable | unavailable |

The routing object records the metric, status, missing_points, before_km,
after_km and reduction_pct. Reduction is 100 × (before − after) / before
using unrounded lengths. Zero baseline gives a null percentage.

Across 15 destinations × 14 durations × 3 paces using all categories,
no month and pending entries allowed, 30 of 47 comparable cases improved.
17 retained the baseline. 289 selections had missing coordinates and 294
other selections had no within-day legs. Missing coordinates take precedence
even on days with one stop. Neither fallback produces a numerical estimate.
The 630 combinations share data and are regression checks, not independent
user conversations or evidence of real-world travel savings.

Reproduce the counts from the project root using Python.

```python
import sqlite3
from collections import Counter
from contextlib import closing
from travelmind.storage import build
from travelmind.services.itinerary import create_itinerary

with closing(sqlite3.connect(":memory:")) as db:
    build(db)
    print(Counter(
        create_itinerary(db, city, days, pace=pace)["routing"]["status"]
        for city, in db.execute("SELECT slug FROM cities")
        for days in range(1, 15)
        for pace in ("relaxed", "balanced", "packed")
    ))
```
