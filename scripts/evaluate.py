"""TravelMind evaluation. Default mode uses scripted model replies and no network."""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from travelmind.agent import Agent
from travelmind.avalai import AvalAI, DEFAULT_MODEL
from travelmind.providers.open_meteo import OpenMeteoProvider
from travelmind.storage import build

SUITE = ROOT / "evals/scenarios.json"


class WeatherFixture(OpenMeteoProvider):
    """Fixed clock and data. Network is never used for weather."""
    def __init__(self, db):
        super().__init__(db, clock=lambda: date(2026, 12, 28))

    def forecast_many(self, city, dates):
        rain = {"2026-12-29": 0, "2026-12-30": 95, "2026-12-31": 10}
        return {day: dict(city=city, date=day, weather_code=3, temperature_max_c=20,
                          precipitation_probability_max_pct=rain[day], cache="fixture",
                          source_type="live_api", provider="synthetic fixture")
                for day in dates if day in rain}


def check(step, trace, answer):
    errors = []
    calls = [x[0] for x in trace]
    expected = [step["tool"]] if step["tool"] else []
    if calls != expected:
        errors.append(f"expected tools {expected}, saw {calls}")
    elif expected:
        _, args, result = trace[0]
        for field in ("arguments", "result"):
            for path, target in step[field].items():
                actual = args if field == "arguments" else result
                try:
                    for part in path.split("."):
                        actual = len(actual) if part == "#" else actual[int(part) if part.isdigit() else part]
                except (KeyError, TypeError, IndexError):
                    errors.append(f"{field}.{path} missing")
                    continue
                if path in ("city", "origin") and isinstance(actual, str):
                    actual, target = actual.casefold(), target.casefold()
                if path == "interests" and isinstance(actual, list):
                    actual, target = sorted(actual), sorted(target)
                if type(actual) != type(target) or actual != target:
                    errors.append(f"{field}.{path}: expected {target!r}, saw {actual!r}")
    for pattern in step["patterns"]:
        if not re.search(pattern, answer, re.I):
            errors.append(f"missing answer pattern {pattern}")
    return errors


def scripted(case):
    replies = []
    for i, step in enumerate(case["steps"]):
        if step["tool"]:
            replies.append({"tool_calls": [{"id": str(i), "type": "function", "function": {
                "name": step["tool"], "arguments": json.dumps(step["arguments"])}}]})
        replies.append({"content": step["fixture_reply"] or "[ITINERARY]"})
    return Mock(side_effect=replies)


def run_case(case, client=None):
    records = []
    with closing(sqlite3.connect(":memory:")) as db:
        build(db)
        agent = Agent(db, client if client is not None else scripted(case), WeatherFixture(db))
        for step in case["steps"]:
            try:
                answer = agent.reply(step["prompt"])
                errors = check(step, agent.trace, answer)
            except RuntimeError as exc:
                if str(exc).startswith(("AvalAI HTTP", "Cannot connect")):
                    raise
                answer, errors = "", [str(exc)]
            if any("error" in event or "error" in event.get("result", {}) for event in agent.events):
                errors.append("invalid or unsuccessful tool attempt")
            records.append(dict(prompt=step["prompt"], answer=answer, events=agent.events,
                                attempts=agent.attempts, errors=errors))
    return dict(id=case["id"], passed=not any(r["errors"] for r in records), turns=records)


def digest(paths):
    h = hashlib.sha256()
    for path in sorted(paths):
        h.update(path.relative_to(ROOT).as_posix().encode())
        h.update(path.read_bytes())
    return h.hexdigest()


def save(path, data, secret):
    raw = json.dumps(data, ensure_ascii=False, indent=2)
    if secret:
        raw = raw.replace(json.dumps(secret)[1:-1], "[REDACTED]")
    temp = path.with_suffix(".tmp")
    temp.write_text(raw, encoding="utf-8")
    temp.replace(path)


def report(run, baseline=None):
    old = {r["id"]: r for r in baseline["results"]} if baseline else {}
    lines = ["# TravelMind evaluation", "", f"Mode: {run['mode']} | Model: {run['model']}",
             "Synthetic weather. Clock fixed at 2026-12-28. Review answers manually.",
             f"Passed: {sum(r['passed'] for r in run['results'])}/{len(run['cases'])}", ""]
    for case, row in zip(run["cases"], run["results"], strict=True):
        key = row["id"]
        status = "PASS" if row["passed"] else "FAIL"
        if old:
            status = ("PASS" if old[key]["passed"] else "FAIL") + " → " + status
        lines += [f"## {key} | {status}", "", case["expected"], ""]
        for spec, turn in zip(case["steps"], row["turns"], strict=True):
            criteria = {k: spec[k] for k in ("tool","arguments","result","patterns")}
            lines += ["Input: " + turn["prompt"], "Criteria: " + json.dumps(criteria),
                      "Checks: " + (" | ".join(turn["errors"]) or "All matched"),
                      "", "    " + turn["answer"].replace("\n", "\n    "), ""]
        lines += ["Reviewer finding: ___", "", "Decision and reason: ___", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Use paid AvalAI for 24 turns")
    parser.add_argument("--run", default="offline")
    parser.add_argument("--compare", type=Path)
    opt = parser.parse_args()
    if not re.fullmatch("[A-Za-z0-9_-]+", opt.run):
        parser.error("Use a simple run name")
    cases = json.loads(SUITE.read_text(encoding="utf-8"))
    mode = "avalai" if opt.live else "scripted"
    key, client, model = "", None, "scripted"
    if opt.live:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env", interpolate=False)
        key = os.getenv("AVALAI_API_KEY", "").strip()
        if not key:
            parser.error("Missing AVALAI_API_KEY")
        model = os.getenv("AVALAI_MODEL") or DEFAULT_MODEL
        client = AvalAI(key, model)
    meta = dict(mode=mode, model=model, suite=digest([SUITE, Path(__file__).resolve()]),
                data=digest((ROOT/"data").glob("*.csv")),
                code=digest([*(ROOT/"travelmind").rglob("*.py"), ROOT/"travelmind/schema.sql"]))
    out = ROOT / "evals" / "runs" / mode
    out.mkdir(parents=True, exist_ok=True)
    path = out / (opt.run + ".json")
    baseline = None
    if opt.compare:
        baseline = json.loads(opt.compare.read_text(encoding="utf-8"))
        if (opt.compare.resolve() == path.resolve() or len(baseline["results"]) != len(cases)
                or any(baseline[k] != meta[k] for k in ("mode","model","suite","data"))):
            parser.error("Use a separate, complete baseline with matching suite, model, mode and data")
    run = dict(**meta, cases=cases, results=[], started=datetime.now(timezone.utc).isoformat())
    if path.exists():
        run = json.loads(path.read_text(encoding="utf-8"))
        if any(run[k] != v for k, v in meta.items()):
            parser.error("Run configuration changed. Choose a new --run name")
    for case in cases[len(run["results"]):]:
        print(case["id"], flush=True)
        try:
            row = run_case(case, client)
        except RuntimeError as exc:
            if str(exc).startswith(("AvalAI HTTP", "Cannot connect")):
                raise SystemExit(f"{exc} Resume with the same command.") from None
            raise
        print("PASS" if row["passed"] else "FAIL", flush=True)
        run["results"].append(row)
        save(path, run, key)
    persisted = json.loads(path.read_text(encoding="utf-8"))
    md = path.with_suffix(".comparison.md" if baseline else ".md")
    if not md.exists():
        md.write_text(report(persisted, baseline), encoding="utf-8")
    print(mode, sum(r["passed"] for r in run["results"]), "/", len(cases), path, md)


if __name__ == "__main__":
    main()
