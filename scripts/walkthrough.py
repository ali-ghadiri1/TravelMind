"""Offline demo of real state merging with scripted model proposals."""
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from travelmind.agent import Agent
from travelmind.storage import build
from travelmind.tracing import Session


def proposal(identifier, **kwargs):
    return {"tool_calls":[dict(id=identifier,type="function",
            function=dict(name="create_itinerary",arguments=json.dumps(kwargs)))]}


def main():
    done = {"content":"[ITINERARY]"}
    client = Mock(side_effect=[
        proposal("a",city="Isfahan",origin="Tehran",guests=2,days=2,budget=31000000), done,
        proposal("b",guests=3), done])
    with closing(sqlite3.connect(":memory:")) as db:
        build(db)
        agent = Agent(db, client)
        session = Session(agent)
        print("Offline demonstration. Model proposals are scripted. Tools and calculations run locally.")
        for question in ("Two days in Isfahan from Tehran for two, 31 million toman total.",
                         "My sister is joining. Keep our combined spending limit.",
                         "Breakfast is mandatory and must be excluded."):
            print("\nYou >",question)
            answer = session.reply(question)
            for event in agent.events:
                print("Model proposal",event["model_arguments"])
                print("Resolved",event["name"],event["arguments"])
            print("Model attempts",agent.attempts)
            print("TravelMind >",answer)


if __name__ == "__main__":
    main()
