import csv
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

DATA = Path(__file__).parent.parent / "data"


def read_rows(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def classify(row, slug="shiraz"):
    """Reject inconsistent evidence, quarantine restricted offers."""
    url = urlsplit(row["url"])
    params = parse_qs(url.query)
    start, end = map(date.fromisoformat, (row["arrival"], row["departure"]))
    date.fromisoformat(row["observed"])
    if (url.hostname != "tikhotel.com" or not url.path.startswith(f"/hotels/iran/{slug}/")
            or not row["city"].strip() or not row["property"].strip()
            or params.get("check_in") != [start.isoformat()]
            or params.get("check_out") != [end.isoformat()]
            or end - start != timedelta(days=1)
            or min(int(row["capacity"]), int(row["toman"])) <= 0):
        raise ValueError(f"Invalid observation: {row}")
    label = row["room"].lower().replace(" ", "").replace("\u200c", "")
    for marker, reason in (("ساعت", "hourly"), ("b2b", "b2b"), ("خارجی", "restricted")):
        if marker in label:
            return reason
    if "اقامتبدونصبحانه" in label:
        return "room_only"
    if "اقامتباصبحانه" in label:
        return "breakfast"
    return "review"


def build(db, reader=read_rows):
    """Atomically refresh derived tables from one reviewed snapshot."""
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
    with db:
        for table in ("destination_profiles", "simulated_rooms", "distances", "place_details", "places", "observations", "hotels", "cities"):
            db.execute(f"DELETE FROM {table}")
        cities = {}
        for item in reader("cities.csv"):
            cities[item["name"]] = item["slug"]
            db.execute(
                "INSERT INTO cities(slug,name,latitude,longitude) VALUES(:slug,:name,:latitude,:longitude)",
                {**item, "latitude": float(item["latitude"]) if item.get("latitude") else None,
                 "longitude": float(item["longitude"]) if item.get("longitude") else None},
            )
        hotels = {}
        for row in reader("rates.csv"):
            slug = cities[row["city"]]
            key = slug, row["property"]
            if key not in hotels:
                hotels[key] = db.execute(
                    "INSERT INTO hotels(city,name) VALUES(?,?)", key
                ).lastrowid
            db.execute("""INSERT INTO observations VALUES(
                :hotel_id,:room,:capacity,:toman,:observed,:arrival,:departure,:url,:status)""",
                dict(row, hotel_id=hotels[key], status=classify(row, slug)))
        for row in reader("places.csv"):
            slug = cities[row["city"]]
            db.execute("INSERT OR IGNORE INTO places VALUES(?,?,?)",
                       (slug, row["name"], row["category"]))
            db.execute("INSERT INTO distances VALUES(?,?,?,?)",
                       (hotels[slug,row["hotel"]], slug, row["name"], int(row["metres"])))

        for row in reader("destination_profiles.csv"):
            db.execute("INSERT INTO destination_profiles VALUES(:slug,:interests,:cool_months,:nature_score,:quiet_score,:room_base_toman)", row)
        for row in reader("regional_places.csv"):
            db.execute("INSERT INTO places VALUES(:city,:name,:category)", row)
        for row in reader("simulated_rooms.csv"):
            db.execute("INSERT INTO simulated_rooms VALUES(:city,:property,:room,:capacity,:breakfast,:base_toman)", row)

        # Supplementary attraction metadata. Empty CSV values become SQL NULL;
        # pending rows are discoverable but must not be presented as verified facts.
        for row in reader("place_details.csv"):
            db.execute(
                """INSERT INTO place_details(
                    city,name,latitude,longitude,visit_duration_min,opening_hours,
                    estimated_fee_toman,best_months,difficulty,source_url,
                    verification_status,source_note
                ) VALUES(
                    :city,:name,:latitude,:longitude,:visit_duration_min,:opening_hours,
                    :estimated_fee_toman,:best_months,:difficulty,:source_url,
                    :verification_status,:source_note
                )""",
                {
                    **row,
                    "latitude": float(row["latitude"]) if row.get("latitude") else None,
                    "longitude": float(row["longitude"]) if row.get("longitude") else None,
                    "visit_duration_min": int(row["visit_duration_min"]) if row.get("visit_duration_min") else None,
                    "estimated_fee_toman": int(row["estimated_fee_toman"]) if row.get("estimated_fee_toman") else None,
                    "opening_hours": row.get("opening_hours") or None,
                    "best_months": row.get("best_months") or None,
                    "difficulty": row.get("difficulty") or None,
                    "source_url": row.get("source_url") or None,
                    "source_note": row.get("source_note") or None,
                    "verification_status": row.get("verification_status") or "pending",
                },
            )
