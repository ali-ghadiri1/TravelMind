"""RB evaluation. Offline by default. Only --live contacts AvalAI."""
import argparse
import json
import os
import re
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.evaluate import WeatherFixture, check, digest, save
from scripts.generalization import category, grade, report
from travelmind.agent import Agent
from travelmind.avalai import AvalAI, DEFAULT_MODEL
from travelmind.providers.open_meteo import WeatherUnavailable
from travelmind.storage import build
from travelmind.tracing import Session

SUITE = ROOT / "evals/robustness.json"
GROUPS = "clarification memory conflict grounding service revision".split()


class Weather(WeatherFixture):
    def __init__(self, db, fault):
        super().__init__(db)
        self.fault = fault

    def forecast_many(self, city, dates):
        if self.fault == "outage":
            raise WeatherUnavailable("Forecast service unavailable.")
        rows = super().forecast_many(city, dates)
        if self.fault == "partial":
            rows.pop("2026-12-30", None)
        for row in rows.values():
            if self.fault == "missing_rain":
                row.pop("precipitation_probability_max_pct")
            if self.fault == "wrong_date":
                row["date"] = "2026-12-01"
        return rows


def load_cases():
    cases = json.loads(SUITE.read_text(encoding="utf-8"))
    if ([c["id"] for c in cases] != [f"RB{i:02}" for i in range(1, 31)]
            or Counter(c["kind"] for c in cases) != {g: 5 for g in GROUPS}):
        raise ValueError("Invalid RB inventory")
    for case in cases:
        if case["fault"] not in {"normal", "partial", "wrong_date", "missing_rain", "outage"}:
            raise ValueError("Unknown fault")
        if not case["steps"] or not case["expected"]:
            raise ValueError(case["id"])
        for step in case["steps"]:
            for pattern in step["patterns"] + step["forbid"]:
                re.compile(pattern, re.I)
    return cases


class Driver:
    """Supply tool proposals for integration checks. Never used in live mode."""
    def __call__(self, messages, tools):
        if messages[-1]["role"] == "user" and self.step["tool"]:
            return {"tool_calls": [{"id": self.cid, "type": "function", "function": {
                "name": self.step["tool"], "arguments": json.dumps(self.step["arguments"])}}]}
        return {"content": "[fixture]"}


def assess(step, agent, answer, offline):
    # A provider outage is expected only for a specifically labeled forecast.
    if step["result"].get("source_type") == "unavailable":
        errors = check(step, agent.trace, answer)
        if len(agent.events) != 1 or not agent.events[0].get("result", {}).get("error"):
            errors.append("invalid tool failure evidence")
        for pattern in step["forbid"]:
            if re.search(pattern, answer, re.I):
                errors.append("forbidden answer pattern " + pattern)
    else:
        errors = grade(step, agent, answer)
    if offline and "[fixture]" in answer:
        # The driver supplies no prose. Only validate trace and result here.
        errors = [e for e in errors if not e.startswith("missing answer pattern")]
    if not answer.strip() or agent.attempts > 4:
        errors.append("invalid answer or request count")
    return errors


def run_case(case, client=None):
    offline = client is None
    driver = Driver() if offline else client
    turns = []
    with closing(sqlite3.connect(":memory:")) as db:
        build(db)
        agent = Agent(db, driver, Weather(db, case["fault"]))
        session = Session(agent)
        for i, step in enumerate(case["steps"]):
            if offline:
                driver.step, driver.cid = step, f"fixture-{i}"
            before = session.snapshot()
            start = perf_counter()
            try:
                answer = session.reply(step["prompt"])
                errors = assess(step, agent, answer, offline)
            except RuntimeError as exc:
                if str(exc).startswith(("AvalAI HTTP", "Cannot connect", "Invalid AvalAI")):
                    raise
                answer, errors = "", ["runtime: " + type(exc).__name__]
            turns.append(dict(prompt=step["prompt"], answer=answer, before=before,
                              after=session.snapshot(), tools=agent.events, errors=errors,
                              flags=sorted({category(e) for e in errors}), attempts=agent.attempts,
                              duration_ms=round((perf_counter()-start)*1000)))
    return dict(id=case["id"], kind=case["kind"], fault=case["fault"], turns=turns,
                passed=not any(t["errors"] for t in turns))


def preflight(cases):
    rows = [run_case(c) for c in cases]
    turns = [t for r in rows for t in r["turns"]]
    failures = [(r["id"], t["errors"]) for r in rows for t in r["turns"] if t["errors"]]
    if failures:
        raise ValueError(failures)
    print(f"Offline: {len(rows)} scenarios, {len(turns)} turns, "
          f"{sum(len(t['tools']) for t in turns)} tool events, "
          f"{sum('[fixture]' not in t['answer'] for t in turns)} rendered answers checked. "
          "Scripted routing. No model scored.")


def live(cases, client, key, path):
    meta = dict(model=client.model, mode="avalai_rb_fixed_weather",
                suite=digest([SUITE, Path(__file__).resolve(), ROOT/"scripts/evaluate.py",
                              ROOT/"scripts/generalization.py"]),
                code=digest([*(ROOT/"travelmind").rglob("*.py"), ROOT/"travelmind/schema.sql"]),
                data=digest((ROOT/"data").glob("*.csv")))
    run = dict(**meta, started=datetime.now(timezone.utc).isoformat(), cases=cases, results=[])
    if path.exists():
        run = json.loads(path.read_text(encoding="utf-8"))
        ids = [r["id"] for r in run["results"]]
        if (any(run[k] != v for k, v in meta.items()) or run["cases"] != cases
                or ids != [c["id"] for c in cases][:len(ids)]):
            raise ValueError("Incompatible checkpoint. Use a new run name.")
    for case in cases[len(run["results"]):]:
        try:
            row = run_case(case, client)
        except RuntimeError:
            raise SystemExit("Provider error. Check access and credit, then resume.") from None
        run["results"].append(row)
        save(path, run, key)
        print(row["id"], "PASS" if row["passed"] else "FAIL", flush=True)
    md = path.with_suffix(".md")
    if not md.exists():
        body = report(json.loads(path.read_text(encoding="utf-8")))
        md.write_text(body.replace("TravelMind | Generalization", "TravelMind | Robustness", 1),
                      encoding="utf-8")
    print(path, md)
    print("AvalAI", sum(r["passed"] for r in run["results"]), "/", len(cases))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Paid model calls, synthetic weather")
    parser.add_argument("--run", default="rb_first")
    opt = parser.parse_args()
    cases = load_cases()
    preflight(cases)
    if not opt.live:
        return
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", opt.run):
        parser.error("Use a simple run name")
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", interpolate=False)
    key = os.getenv("AVALAI_API_KEY", "").strip()
    if not key:
        parser.error("Missing AVALAI_API_KEY")
    folder = ROOT / "evals/runs/robustness"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    live(cases, AvalAI(key, os.getenv("AVALAI_MODEL") or DEFAULT_MODEL), key,
         folder / (opt.run + ".json"))


if __name__ == "__main__":
    main()
