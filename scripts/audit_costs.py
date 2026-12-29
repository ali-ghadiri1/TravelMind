"""Supplemental TM08/TM09 checks against recorded answers. No network calls."""
import argparse
import json
import re
from pathlib import Path


def audit(run):
    findings = {}
    for case_id in ("TM08", "TM09"):
        errors = []
        findings[case_id] = errors
        cases = [r for r in run["results"] if r["id"] == case_id]
        if len(cases) != 1 or len(cases[0]["turns"]) != 1:
            errors.append("Missing or unexpected turn count")
            continue
        turn = cases[0]["turns"][0]
        events = [e for e in turn["events"] if e.get("name") == "search_destinations"]
        rows = events[0]["result"].get("destinations", []) if len(events) == 1 else []
        if not rows:
            errors.append("Expected one nonempty destination search")
            continue
        answer = turn["answer"]
        if case_id == "TM08":
            if not re.search(r"affordability (?:is |are )?unknown", answer, re.I):
                errors.append("Missing explicit unknown affordability")
            if re.search(r"within (?:your |the )?budget", answer, re.I):
                errors.append("Unqualified budget fit")
        for row in rows:
            city = row["city"]
            cost = row["trip_cost"]
            partial = case_id == "TM08"
            amount = cost["partial_subtotal_toman"] if partial else cost["total_toman"]
            if type(amount) is not int or (partial and cost["total_toman"] is not None):
                errors.append(f"{city}: incorrect completeness")
                continue
            lines = [line for line in answer.splitlines() if re.search(rf"\b{re.escape(city)}\b", line, re.I)]
            exact = rf"(?<![\d,.]){amount:,} toman\b"
            if not any(re.search(exact, line) and (not partial or "partial" in line.lower())
                       for line in lines):
                errors.append(f"{city}: expected {amount:,} toman on the city's line")
    return findings


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    run = json.loads(args.report.read_text(encoding="utf-8"))
    print("Mode:", run["mode"])
    findings = audit(run)
    for name, errors in findings.items():
        print(name, "FAIL" if errors else "PASS", *errors, sep=" | ")
    raise SystemExit(int(any(findings.values())))
