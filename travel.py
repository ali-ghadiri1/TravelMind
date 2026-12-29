"""TravelMind | Offline lodging search"""
import argparse
import sqlite3

from travelmind.storage import DATA, build
from travelmind.tools import options


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--city", default="شیراز")
    parser.add_argument("--guests", type=int, default=2)
    parser.add_argument("--budget", type=int, default=3000000, help="Toman per room")
    parser.add_argument("--arrival", default="2026-12-27")
    parser.add_argument("--breakfast", action="store_true")
    args = parser.parse_args()
    db = sqlite3.connect(DATA / "catalog-v2.sqlite")
    try:
        build(db)
        print(f"{args.city} | نمونه ثبت‌شده برای یک شب | بدون تأیید موجودی یا قیمت فعلی")
        rows = options(db, args.guests, args.budget, args.arrival, args.breakfast, args.city)
        for hotel, room, amount, url in rows:
            print(f"{hotel} | {room} | {amount:,} تومان\n{url}")
        if not rows:
            print("برای این شرایط داده‌ای در نمونه نداریم.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
