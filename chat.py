"""Interactive English travel advisor via AvalAI."""
import argparse
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

from travelmind.agent import Agent
from travelmind.avalai import AvalAI, DEFAULT_MODEL
from travelmind.providers.open_meteo import OpenMeteoProvider
from travelmind.storage import build
from travelmind.tracing import Session


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trace", action="store_true", help="Save full local evaluation transcripts")
    args = parser.parse_args()
    directory = Path(__file__).parent / "traces" if args.trace else None
    load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
    key = os.getenv("AVALAI_API_KEY", "").strip()
    if not key:
        raise SystemExit("Set AVALAI_API_KEY in .env or your environment.")
    client = AvalAI(key, os.getenv("AVALAI_MODEL") or DEFAULT_MODEL)
    db = sqlite3.connect(":memory:")
    build(db)
    cache_ttl = int(os.getenv("WEATHER_CACHE_TTL_SECONDS", "10800"))
    weather = OpenMeteoProvider(db, cache_ttl=cache_ttl)
    session = Session(Agent(db, client, weather), directory)
    print(f"AvalAI | {client.model} | /reset | /exit")
    print("Messages and tool results go to AvalAI. Up to 4 paid requests per turn.")
    print("Weather forecasts use Open-Meteo (free non-commercial API; cached locally).")
    while True:
        question = input("You > ").strip()
        if question == "/exit":
            break
        if question == "/reset":
            session = Session(Agent(db, client, weather), directory)
            continue
        if question:
            try:
                answer = session.reply(question)
                for name, tool_args, result in session.agent.trace:
                    print(f"[{name}] {tool_args}")
                print("TravelMind >", answer)
            except RuntimeError as err:
                print(err)
    db.close()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
    except ValueError as err:
        raise SystemExit(str(err))
