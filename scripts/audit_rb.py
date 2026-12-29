"""Compare complete live robustness logs without modifying their scores or calling APIs."""
import argparse
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.review_rb import recheck
from scripts.robustness import load_cases, digest
from scripts.rb_evidence import clarification, evidence

VERSION = "0.13.0"
FIELDS = ("suite", "data", "model", "mode")


def inspect_turn(case, step, turn):
    if step["prompt"] != turn["prompt"]:
        raise ValueError("Prompt mismatch")
    errors = recheck(step, turn)
    notes = evidence(turn)
    if not step["tool"]:
        # Replace affirmative regex checks only. Keep tool, runtime and forbidden checks.
        errors = [e for e in errors if not e.startswith("missing answer pattern")]
        notes += clarification(case["id"], step, turn["answer"])
    prior = []
    for event in turn["tools"]:
        if event.get("reused"):
            if event.get("name") != "search_destinations" or not any(
                    all(p.get(k) == event.get(k) for k in ("name", "arguments", "result"))
                    for p in prior):
                errors.append("reuse without matching earlier execution")
        elif "result" in event:
            prior.append(event)
    status = "FAIL" if errors else "REVIEW" if notes else "PASS"
    return dict(status=status, errors=errors, review=notes)


def summarize(run):
    cases = load_cases()
    if run["mode"] != "avalai_rb_fixed_weather" or cases != run["cases"]:
        raise ValueError("Expected complete live RB logs with the local case definitions")
    rows, times, attempts, events, reuse = [], [], 0, 0, 0
    for case, row in zip(cases, run["results"], strict=True):
        if row["id"] != case["id"] or row["kind"] != case["kind"] or row["fault"] != case["fault"]:
            raise ValueError("Case identity mismatch")
        if row["passed"] != (not any(t["errors"] for t in row["turns"])):
            raise ValueError("Inconsistent original score")
        checks = []
        for step, turn in zip(case["steps"], row["turns"], strict=True):
            for key in ("duration_ms", "attempts"):
                if type(turn[key]) is not int or turn[key] < 0:
                    raise ValueError("Invalid metric " + key)
            times.append(turn["duration_ms"])
            attempts += turn["attempts"]
            events += len(turn["tools"])
            reuse += sum(bool(e.get("reused")) for e in turn["tools"])
            checks.append(inspect_turn(case, step, turn))
        status = min((t["status"] for t in checks), key=("FAIL", "REVIEW", "PASS").index)
        rows.append(dict(id=case["id"], group=case["kind"], original=row["passed"],
                         status=status, turns=checks))
    counts = Counter(r["status"] for r in rows)
    metrics = dict(original=sum(r["original"] for r in rows),
                   **{k: counts[k] for k in ("PASS", "REVIEW", "FAIL")},
                   turns=len(times), attempts=attempts, tool_events=events, reused=reuse,
                   mean_ms=round(statistics.mean(times), 2), median_ms=statistics.median(times),
                   p95_ms=sorted(times)[math.ceil(.95*len(times))-1])
    return dict(code=run["code"], started=run["started"], metrics=metrics, cases=rows)


def compare(runs):
    if not runs:
        raise ValueError("At least one run required")
    meta = {k: runs[0][k] for k in FIELDS}
    if any(r[k] != meta[k] for r in runs for k in FIELDS):
        raise ValueError("Incompatible model, mode, suite or data")
    builds = [summarize(r) for r in runs]
    for b in builds[1:]:
        b["changes_vs_first"] = {a["id"]: [a["status"], c["status"]]
            for a, c in zip(builds[0]["cases"], b["cases"], strict=True)
            if a["status"] != c["status"]}
    sources = [ROOT / "scripts" / (n + ".py") for n in
               ("audit_rb", "rb_evidence", "review_rb", "robustness", "generalization", "evaluate")]
    return dict(version=VERSION, evaluator=digest(sources), **meta, builds=builds)


def markdown(doc):
    builds = doc["builds"]
    lines = ["# TravelMind | Offline robustness audit", "",
             f"Evaluator {VERSION} · {doc['model']} · fixed synthetic weather",
             "", "Original counts use the frozen grader. The audit applies a separate rubric.",
             "REVIEW flags uncertain evidence. Inspect those turns before drawing conclusions.",
             "", "| Metric | " + " | ".join(b["code"][:12] for b in builds) + " |",
             "|---|" + "---:|"*len(builds)]
    for key in builds[0]["metrics"]:
        lines.append("| " + key + " | " + " | ".join(str(b["metrics"][key]) for b in builds) + " |")
    for b in builds:
        lines.extend(["", "## " + b["code"][:12], "", "Recorded start " + b["started"], ""])
        for cid, (old, new) in b.get("changes_vs_first", {}).items():
            lines.append(f"- {cid} changed from {old} to {new} relative to the first run.")
        for row in b["cases"]:
            for index, turn in enumerate(row["turns"], 1):
                why = turn["errors"] + turn["review"]
                if why:
                    lines.append(f"- {row['id']} turn {index} · {turn['status']} — " + " / ".join(why))
            if not row["original"] and row["status"] == "PASS":
                lines.append(f"- {row['id']} passes the revised rubric after an original failure.")
    lines += ["", "## Interpretation", "",
              "Each build covers 30 scenarios. A failed turn takes precedence over review. "
              "A pass means the implemented checks found no issue. Review flags are separate from failures.",
              "", "Latency includes local turns. P95 uses nearest rank. Attempts do not measure token cost.",
              "", "The rubric was developed with these logs. Use fresh examples to assess generalization.",
              "", "Evaluator digest `" + doc["evaluator"] + "`"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, help="New directory for audit.json and audit.md")
    args = parser.parse_args()
    doc = compare([json.loads(p.read_text(encoding="utf-8")) for p in args.logs])
    report = markdown(doc)
    print(report)
    if args.out:
        args.out.mkdir(parents=True, mode=0o700, exist_ok=False)
        (args.out/"audit.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
        (args.out/"audit.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
