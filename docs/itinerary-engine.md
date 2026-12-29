# TravelMind 0.7.1 — Day-level sightseeing drafts

The service reads the SQLite catalog through find_places. It runs offline and
returns a JSON-compatible dictionary. It does not modify the database or call
AvalAI. No chat tool is registered in this step.

## Try it from the project root

```bash
python -m unittest discover -s tests -p 'test_itinerary.py' -v
python -m unittest discover -s tests -q
python - <<'PY'
import sqlite3
from contextlib import closing
from travelmind.storage import build
from travelmind.services.itinerary import create_itinerary

with closing(sqlite3.connect(":memory:")) as db:
    build(db)
    plan = create_itinerary(db, "Masal", 4, month=7)
    for day in plan["days"]:
        print("Day", day["day"], ", ".join(s["name"] for s in day["stops"]) or "Free")
    print(plan["notice"])
PY
```

With the current snapshot, expect Masal highlands and Olasbelangah on
separate days, followed by two free days. With category="nature", only
Olasbelangah matches. This reflects catalog coverage, not local availability.

## Contract and decisions

- Supply a city slug or Persian city name and 1–14 days. Unknown cities raise
  ValueError. Use month=None for an unspecified month. Convert the destination
  tool's 0 sentinel to None before calling. Otherwise use 1–12.
- Omit category or use "all" for no filter. A specific category is exact.
  Destination preferences such as quiet are not attraction categories.
- Pending entries are labeled. Set verified_only=True for reviewed entries
  only. Rejected and needs_review rows are always excluded.
- The repository reads up to 200 rows per request. Review pagination before
  expanding past this per-city limit. Verified places rank first, with seasonal
  matches before unknown months and then nonmatches. Ties use catalog names.
  A nonmatch does not establish closure. Seasonal flags are 1, null or 0.
- Relaxed, balanced (default) and packed allow 1, 2 and 3 stops per day.
  Round-robin allocation distributes distinct catalog entries across days
  before adding second stops. The database enforces unique city/name pairs.
- Coverage is empty, partial or all_days. Each covered day has at least one
  stop. Stop counts do not guarantee feasible travel. No routing, opening
  hours, accessibility assessment, weather, admission fees or trip budget
  checks are included. Keep the notice and verification labels when rendering.
