"""Offline diagnostic only. Reuse prior calls and answers, never a new model score."""
import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.generalization import load_cases, grade, WeatherFixture, digest, SUITE
from travelmind.agent import Agent
from travelmind.storage import build


def replay(run):
    cases = load_cases()
    suite = digest([SUITE, ROOT/"scripts/evaluate.py", ROOT/"scripts/generalization.py"])
    if run["suite"] != suite or run["cases"] != cases or run["data"] != digest((ROOT/"data").glob("*.csv")):
        raise ValueError("Suite or data mismatch")
    for case, record in zip(cases, run["results"], strict=True):
        if record["id"] != case["id"]:
            raise ValueError("Unexpected case order")
        with closing(sqlite3.connect(":memory:")) as db:
            build(db)
            client = Mock()
            agent = Agent(db, client, WeatherFixture(db))
            failures, reused, attempts = [], 0, 0
            for step, turn in zip(case["steps"], record["turns"], strict=True):
                if turn["prompt"] != step["prompt"]:
                    raise ValueError("Prompt mismatch")
                replies = []
                for i in range(1, turn["attempts"]):
                    calls = [{"id":e["id"], "type":"function",
                              "function":{"name":e["name"], "arguments":e["model_arguments"]}}
                             for e in turn["tools"] if e["attempt"] == i]
                    if not calls:
                        raise ValueError("Missing original calls")
                    replies.append({"tool_calls": calls})
                # Stored text is the previously displayed answer. Raw final prose
                # was not recorded. Do not treat this as model regeneration.
                client.side_effect = replies + [{"content":turn["answer"]}]
                answer = agent.reply(turn["prompt"])
                failures.extend(grade(step, agent, answer))
                reused += sum(e.get("reused", False) for e in agent.events)
                attempts += agent.attempts
            yield case["id"], record["passed"], failures, reused, attempts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    opt = parser.parse_args()
    rows = list(replay(json.loads(opt.source.read_text(encoding="utf-8"))))
    for name, old, errors, reused, attempts in rows:
        print(name, "PASS" if old else "FAIL", "->", "FAIL" if errors else "PASS",
              "reused:", reused, "mock attempts:", attempts, *errors)
    print("Offline trace replay only:", sum(not row[2] for row in rows), "/", len(rows))
