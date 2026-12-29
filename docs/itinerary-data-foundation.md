# TravelMind v0.7.0 — Itinerary data foundation (step 1)

## Scope
This increment adds a normalized metadata table for attractions and a read-only
repository. It does **not** yet schedule visits, compute routes, or claim that
unverified attraction details are factual.

## Data model
`places` remains the canonical attraction identity table. `place_details`
contains optional planning metadata and has a composite foreign key to
`places(city, name)`.

All newly seeded rows use `verification_status=pending`. Coordinates, visit
duration, opening hours, fees, best months, difficulty, and source URL remain
NULL/empty until verified from a trustworthy source. This avoids fabricating
operational details.

## Files
- `schema.sql`: adds `place_details`.
- `storage.py`: loads `data/place_details.csv` into the new table.
- `data/place_details.csv`: one metadata row for each currently known attraction.
- `travelmind/repositories/attraction_repository.py`: safe read-only retrieval.
- `tests/test_attraction_repository.py`: repository and data-integrity tests.

## Integration instructions
Copy `travelmind/schema.sql` into the existing `travelmind/` package, replacing the current `travelmind/schema.sql` after backup.
Copy `storage.py` to `travelmind/storage.py` (replace after backup).
Copy `data/place_details.csv` into the existing `data/` directory.
Copy `travelmind/repositories/` into the existing `travelmind/` package.
Copy `tests/test_attraction_repository.py` into `tests/`.

Then rebuild the local SQLite database using the project's normal startup/build
path. `storage.build()` refreshes derived tables from CSV snapshots, so it will
load the new metadata file as part of the same transaction.

## Repository usage
```python
from travelmind.repositories.attraction_repository import find_places

places = find_places(db, "Masal", category="nature", month=7)
verified = find_places(db, "Masal", verified_only=True)
```

`seasonal_match` is:
- `1`: month is listed in `best_months`;
- `0`: a known list excludes the month;
- `None`: season data is not known or no month was requested.

## Known limitations
- All metadata seeded in this increment is pending verification.
- Existing city coordinates are not copied to attraction coordinates.
- Existing hotel-to-place distances are not equivalent to attraction-to-attraction
  route distances.
- No route provider, opening-hour validation, or itinerary scheduler is added yet.
