"""Compare TravelMind 0.8.0 and 0.8.1 on identical catalog selections."""
import argparse
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from travelmind.storage import build
from travelmind.services.itinerary import create_itinerary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--city", default="Shiraz")
    parser.add_argument("--days", type=int, choices=range(1, 15), default=2)
    parser.add_argument("--pace", choices=("relaxed", "balanced", "packed"), default="balanced")
    with closing(sqlite3.connect(":memory:")) as db:
        build(db)
        try:
            plan = create_itinerary(db, **vars(parser.parse_args()))
        except ValueError as exc:
            parser.error(str(exc))
    for day in plan["days"]:
        print(f"Day {day['day']}:", " -> ".join(s["name"] for s in day["stops"]) or "Free")
    r = plan["routing"]
    print("Status:", r["status"], "| Missing points:", r["missing_points"])
    if r["before_km"] is not None:
        print(f"Within-day straight-line sum: {r['before_km']:.3f} -> {r['after_km']:.3f} km")
        if r["reduction_pct"] is not None:
            print(f"Reduction: {r['reduction_pct']:.2f}%")
    print("Excludes hotels, roads, travel time and transfers between days.")


if __name__ == "__main__":
    main()
