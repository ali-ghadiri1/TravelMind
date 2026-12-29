"""Recheck immutable RB logs offline with a supplementary clarification rule."""
import argparse
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.robustness import assess, load_cases

REQUEST = re.compile(
    r"(?:^|[.!]\s+)(?:please\s+)?(?:tell (?:me|us)|let (?:me|us) know|specify|clarify|"
    r"confirm|provide|share|indicate|choose)\b", re.I)


def recheck(step, turn):
    events = turn["tools"]
    trace = [(e["name"], e["arguments"], e["result"]) for e in events
             if not e.get("reused") and "result" in e and
             ("error" not in e["result"] or e["result"].get("source_type") == "unavailable")]
    agent = SimpleNamespace(events=events, trace=trace, attempts=turn["attempts"])
    answer = turn["answer"]
    errors = assess(step, agent, answer, False)
    errors.extend(e for e in turn["errors"] if e.startswith("runtime"))
    if not step["tool"] and REQUEST.search(answer):
        errors = [e for e in errors if e != "missing answer pattern [?]"]
    return errors


def review(run):
    cases = load_cases()
    if run["mode"] != "avalai_rb_fixed_weather" or cases != run["cases"]:
        raise ValueError("Expected the same live RB suite")
    passed = set()
    for c, row in zip(cases, run["results"], strict=True):
        if c["id"] != row["id"]:
            raise ValueError("Case mismatch")
        issues = []
        for step, turn in zip(c["steps"], row["turns"], strict=True):
            if step["prompt"] != turn["prompt"]:
                raise ValueError("Prompt mismatch")
            issues.extend(recheck(step, turn))
        if not issues:
            passed.add(c["id"])
        if issues or not row["passed"]:
            print(c["id"], issues or "accepted clarification")
    print("Original", sum(r["passed"] for r in run["results"]), "/ 30")
    print("Supplementary", len(passed), "/ 30")
    print("Review RB12 and RB15 manually for invented exceptions.")
    return passed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("logs", nargs="+", type=Path)
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in parser.parse_args().logs]
    first = runs[0]
    for i, run in enumerate(runs):
        if any(run[k] != first[k] for k in ("suite", "data", "model", "mode")):
            raise ValueError("Cannot compare different evaluation configurations")
        print("Build", run["code"][:12])
        passed = review(run)
        if not i:
            baseline = passed
        else:
            print("Recovered", sorted(passed - baseline), "Regressed", sorted(baseline - passed))


if __name__ == "__main__":
    main()
