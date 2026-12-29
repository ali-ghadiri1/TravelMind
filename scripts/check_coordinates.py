"""Audit the local coordinate snapshot without a network or API key."""
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from travelmind.storage import build


def main():
    with closing(sqlite3.connect(":memory:")) as db:
        build(db)
        rows = db.execute("""
            SELECT p.city, COUNT(*), COUNT(d.latitude),
                   SUM(CASE WHEN d.latitude IS NOT NULL AND d.longitude IS NOT NULL
                            AND d.source_url IS NOT NULL THEN 1 ELSE 0 END),
                   COUNT(d.longitude)
            FROM places p LEFT JOIN place_details d USING(city, name)
            GROUP BY p.city ORDER BY p.city
        """).fetchall()
        found = total = 0
        for city, count, lat, sourced, lon in rows:
            if lat != sourced or lon != sourced:
                raise SystemExit(f"Incomplete or unsourced coordinate pair in {city}")
            print(f"{city:12} {sourced}/{count}")
            found += sourced
            total += count
        print(f"Sourced coordinates: {found}/{total} | Missing: {total - found}")
        print("Reference points only. Access and opening hours remain unverified.")


if __name__ == "__main__":
    main()
