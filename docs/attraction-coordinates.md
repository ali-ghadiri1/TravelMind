# TravelMind 0.8.0 — Attraction coordinates

Replace data/place_details.csv in the 0.7.2 project. Add scripts/check_coordinates.py
and tests/test_place_coordinates.py. Restart chat to reload SQLite. No API key,
schema migration, additional package or network request is needed.

## Source and scope

The 2026-12-28 snapshot contains 41 distinct Wikidata items for 51 catalog
places across 15 destination groups. 14 groups have at least one sourced
point. All ten Shiraz entries have points. Neither Masal entry has one.
Read source_url per row to inspect the item and its P625 coordinate.
The structured data is [CC0](https://www.wikidata.org/wiki/Wikidata:Licensing).
This snapshot uses no OpenStreetMap data or public geocoding service.

Candidate items were identified through English and Persian Wikipedia article
links to Wikidata. P625 values were converted from degrees, minutes and seconds
to decimal latitude and longitude (degrees + minutes/60 + seconds/3600 for
north and east) and rounded to six decimal places. Stored digits do not imply
survey accuracy. Wikimedia pages can share the same source. The item link
documents provenance, not independent verification.

The city is a destination group, not a municipal boundary. A coordinate can
denote a mountain summit, lake, village or building center. Do not treat it
as an entrance, safe access point, road distance or travel-time estimate.
Null pairs remain null where identity, geometry or source coverage is unclear.
Each omitted pair has a reason in source_note. Never substitute city centers.

All records remain pending for visit planning. No opening hours, duration,
admission fees or seasonal recommendations were inferred. The verified-only
filter still excludes these entries. The current scheduler does not use distance.

## Reproduce the checks

From the repository root with the virtual environment active, run

    python scripts/check_coordinates.py
    python -m unittest discover -s tests -p 'test_place_coordinates.py' -v
    python -m unittest discover -s tests -q

The first command reports sourced pairs by city and checks for partial pairs
or missing links. Expected total is 41/51. Tests add bounds, duplicate source,
city-center and repository checks. They run offline and cannot detect changes
on Wikidata. For updates, review each item's identity and point manually,
record the review date and URL, keep both coordinates blank on uncertainty,
then run the checks and review changes in city coverage before release.
