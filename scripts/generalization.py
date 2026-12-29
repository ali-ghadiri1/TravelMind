"""Fresh challenge suite. Default preflight checks fixture contracts only."""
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
from travelmind.agent import Agent, execute
from travelmind.avalai import AvalAI, DEFAULT_MODEL

SUITE = ROOT / "evals/generalization.json"


def load_cases():
    cases = json.loads(SUITE.read_text(encoding="utf-8"))
    if len(cases) != 20 or len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Expected 20 unique cases")
    return cases


def preflight(cases):
    from travelmind.storage import build
    with closing(sqlite3.connect(":memory:")) as db:
        build(db)
        count = 0
        for case in cases:
            for step in case["steps"]:
                for pattern in step["patterns"] + step["forbid"]:
                    re.compile(pattern, re.I)
                if step["tool"]:
                    name, args = step["tool"], step["arguments"]
                    data = execute(db, name, args, WeatherFixture(db))
                    errors = check(dict(step, patterns=[]), [(name, args, data)], "")
                    if errors:
                        raise ValueError((case["id"], errors))
                    count += 1
        return count


def grade(step, agent, answer):
    errors = check(step, agent.trace, answer)
    for pattern in step["forbid"]:
        if re.search(pattern, answer, re.I):
            errors.append("forbidden answer pattern " + pattern)
    if any("error" in e or "error" in e.get("result", {}) for e in agent.events):
        errors.append("invalid tool attempt")
    return errors


def category(error):
    for prefix, label in [("expected tools", "routing"), ("arguments.", "arguments"),
                          ("result.", "tool_result"), ("invalid tool", "validation"),
                          ("runtime", "runtime")]:
        if error.startswith(prefix):
            return label
    return "answer"


def run_case(case, client):
    from travelmind.storage import build
    from travelmind.tracing import Session
    turns = []
    with closing(sqlite3.connect(":memory:")) as db:
        build(db)
        agent = Agent(db, client, WeatherFixture(db))
        session = Session(agent)
        for step in case["steps"]:
            before = session.snapshot()
            started = perf_counter()
            try:
                answer = session.reply(step["prompt"])
                errors = grade(step, agent, answer)
            except RuntimeError as exc:
                if str(exc).startswith(("AvalAI HTTP", "Cannot connect", "Invalid AvalAI")):
                    raise
                answer, errors = "", ["runtime: " + type(exc).__name__]
            turns.append(dict(prompt=step["prompt"], answer=answer, before=before,
                              after=session.snapshot(), attempts=agent.attempts,
                              duration_ms=round((perf_counter()-started)*1000),
                              tools=agent.events, errors=errors,
                              flags=sorted({category(e) for e in errors})))
    return dict(id=case["id"], kind=case["kind"], passed=not any(t["errors"] for t in turns),
                turns=turns)


def report(run):
    rows = run["results"]
    turns = [t for row in rows for t in row["turns"]]
    flags = Counter(f for t in turns for f in t["flags"])
    lines = ["# TravelMind | Generalization", "", f"Model: {run['model']}",
             "Fixed clock 2026-12-28 and synthetic weather.",
             f"Cases passed: {sum(r['passed'] for r in rows)}/{len(rows)}",
             f"Turns: {len(turns)} | Model attempts: {sum(t['attempts'] for t in turns)}",
             f"Flags by turn: {dict(flags)}", "", "| Group | Passed | Total |",
             "|---|---:|---:|"]
    for k in sorted({r["kind"] for r in rows}):
        group = [r for r in rows if r["kind"] == k]
        lines.append(f"| {k} | {sum(r['passed'] for r in group)} | {len(group)} |")
    for case, row in zip(run["cases"], rows, strict=True):
        lines += ["", f"## {row['id']} | {'PASS' if row['passed'] else 'FAIL'}",
                  "", case["expected"], ""]
        for t in row["turns"]:
            lines += [t["prompt"], "", "    " + t["answer"].replace("\n","\n    "),
                      "", "Checks: " + (" / ".join(t["errors"]) or "matched"), ""]
        lines += ["Review: ___", "", "Keep/change and reason: ___"]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Paid AvalAI calls")
    parser.add_argument("--run", default="first")
    opt = parser.parse_args()
    cases = load_cases()
    count = preflight(cases)
    turns = sum(len(c["steps"]) for c in cases)
    print(f"Preflight: {len(cases)} cases, {turns} prompts, {count} tool contracts. No model scored.")
    if not opt.live:
        return
    if not re.fullmatch("[a-zA-Z0-9_-]+", opt.run):
        parser.error("Use a simple run name")
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", interpolate=False)
    key = os.getenv("AVALAI_API_KEY", "").strip()
    if not key:
        parser.error("Missing AVALAI_API_KEY")
    client = AvalAI(key, os.getenv("AVALAI_MODEL") or DEFAULT_MODEL)
    folder = ROOT / "evals/runs/generalization"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = folder / (opt.run + ".json")
    meta = dict(model=client.model, mode="avalai_fixed_weather",
                suite=digest([SUITE, Path(__file__).resolve(), ROOT/"scripts/evaluate.py"]),
                code=digest([*(ROOT/"travelmind").rglob("*.py"), ROOT/"travelmind/schema.sql"]),
                data=digest((ROOT/"data").glob("*.csv")))
    run = dict(**meta, started=datetime.now(timezone.utc).isoformat(), cases=cases, results=[])
    if path.exists():
        run = json.loads(path.read_text(encoding="utf-8"))
        if any(run[k] != v for k,v in meta.items()):
            parser.error("Configuration changed. Choose a new run name.")
    for case in cases[len(run["results"]):]:
        try:
            row = run_case(case, client)
        except RuntimeError:
            raise SystemExit("Provider error. Check access and credit. Resume with the same command.") from None
        run["results"].append(row)
        save(path, run, key)
        print(row["id"], "PASS" if row["passed"] else "FAIL", flush=True)
    md = path.with_suffix(".md")
    if not md.exists():
        md.write_text(report(json.loads(path.read_text(encoding="utf-8"))), encoding="utf-8")
    print(path, md)


if __name__ == "__main__":
    main()
