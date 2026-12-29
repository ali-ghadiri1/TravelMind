# TravelMind 0.14.0 | Semantic judge

## Scope and evidence

This optional second opinion evaluates the last English reply in a conversation. Keep the deterministic tool audit as a separate source of evidence. A judge can miss an unsupported claim, favor its own writing style or misread instructions embedded in a transcript. It cannot certify availability, verify a forecast or replace human review.

The synthetic calibration set contains 12 matched pairs separate from the RB transcripts. Each pair shares a prompt, history and tool evidence. One candidate is acceptable and the other contains an intentional error. The author-assigned labels are provisional. Have a human review them before drawing conclusions. There are four examples per focus, too few for broad claims. Retain a fresh set for future validation after tuning.

## Offline setup

Keep the existing project environment. Put semantic_judge.py in scripts/, judge_calibration.json in evals/ and test_semantic_judge.py in tests/. Run from the project root.

```bash
python -m unittest discover -s tests -p test_semantic_judge.py -q
python -m unittest discover -s tests -q
python scripts/semantic_judge.py
python scripts/semantic_judge.py --log evals/runs/robustness/rb_second.json --cases RB07 RB12 RB15 RB20
```

Expect 24 calibration candidates and five archived turns. Offline preflight checks input structure. All judge calls in the unit tests are simulated.

## Optional paid calibration

Set AVALAI_JUDGE_MODEL in the local .env to a chat model available on your account. Reuse AVALAI_API_KEY. Prefer a different model from the agent and record its exact identifier. The adapter requests temperature zero and JSON text. Confirm provider compatibility in the pilot. No key belongs in test fixtures, output files or version control.

```bash
python scripts/semantic_judge.py --live --run calibration_03 --limit 4
```

Inspect evals/runs/judge/calibration_03.json before continuing. Check reasons and format. If the responses are usable, resume the same run with --limit 20 to process the remaining 20 items. The limit applies to new requests per invocation. An INVALID row stops the run. Inspect the error and use a new name after fixing it. A transport interruption stops the run and an unrecorded attempt may incur a second charge when resumed. Run one writer per name. Change the run name after changing the data, model or evaluator.

## Scoring and review

The judge receives only history, prompt, current tool evidence and candidate answer. The label, target axis, reference rationale and earlier grader verdicts stay local. Each independent request returns a short reason and six ratings covering correctness, groundedness, relevance, instruction following, context retention and decision quality.

Any demonstrated violation gives FAIL. Otherwise UNSURE or inapplicable relevance gives REVIEW. Other valid score sets give PASS. Malformed output gives INVALID. Coverage counts decisive judgments divided by processed rows. Agreement over all rows treats abstentions and invalid output as unmatched. Decided agreement excludes both. Inspect every false acceptance, false rejection, abstention and malformed output. Focus summaries measure overall verdict agreement grouped by the intended challenge. The set has no independent gold labels for each individual axis.

## Optional archive review

After calibration, use a separate run name for each build. This command sends five turns to AvalAI. Earlier prompts and answers within a case and the current tool results are included. Use approved synthetic logs only. No agent or weather API is called.

```bash
python scripts/semantic_judge.py --live --log evals/runs/robustness/rb_second.json --cases RB07 RB12 RB15 RB20 --run rb_second_focus --limit 5
```

Use the same selection for the first build with rb_first.json and --run rb_first_focus. Review RB12 for an invented pricing assumption and RB15 for a neutral choice. Keep per-turn verdicts separate from scenario pass rates. Store judge reports privately because reasons can reproduce input details.
