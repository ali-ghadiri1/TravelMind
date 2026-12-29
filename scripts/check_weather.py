"""Check the live Open-Meteo connection without calling the LLM."""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from travelmind.providers.open_meteo import OpenMeteoProvider, WeatherUnavailable  # noqa: E402
from travelmind.storage import build  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--city", default="شیراز")
    parser.add_argument("--date", required=True, help="Gregorian YYYY-MM-DD, within the next 16 days")
    args = parser.parse_args()

    db = sqlite3.connect(":memory:")
    try:
        build(db)
        result = OpenMeteoProvider(db).forecast(args.city, args.date)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, WeatherUnavailable) as exc:
        raise SystemExit(f"Weather check failed: {exc}") from None
    finally:
        db.close()


if __name__ == "__main__":
    main()
