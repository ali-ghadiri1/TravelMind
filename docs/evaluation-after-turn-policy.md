# TravelMind | Turn policy evaluation

**Decision** — Keep the current policy and freeze this build for the demo. All four previously failing GX cases passed and no previously passing TM or GX case failed. The evidence supports a change in agent behavior on these scenarios. It does not establish perfect performance on new requests.

## Recorded AvalAI runs

Both suites used gpt-4.1-mini, a fixed 2026-12-28 clock and synthetic weather. Each comparison kept the model identifier, mode, case definitions, suite digest and data digest unchanged. Both new runs used code digest prefix `95b5c9c9bec0`. The two earlier builds differed.

| Suite | Earlier → current file | Cases passed | Turns passed | Model attempts | Tool events |
|---|---|---:|---:|---:|---:|
| GX | first.json → second(1).json | 16 → 20 of 20 | 21 → 25 of 25 | 49 → 45 | 25 → 23 |
| TM | revision2.json → gxfix.json | 20 → 20 of 20 | 24 → 24 of 24 | 45 → 45 | 21 → 21 |

GX gained 20 percentage points. The 23 new GX tool events include one reuse, leaving 22 executions. Attempts measure requests, not tokens or monetary cost. TM compares against the last stable revision, not the original 18/20 baseline.

## Evidence and engineering decisions

| Case | Earlier behavior | Observed outcome and decision |
|---|---|---|
| GX05 | A month-only weather request triggered an invalid itinerary attempt. | Ask for the exact start date locally. No model or tool call. Keep the date check. |
| GX06 | The total vacation budget became a nightly room limit. | Ask for the nightly cap locally. No model or tool call. Keep the distinction between trip and room budgets. |
| GX19 | A new unpriced trip inherited two travelers and produced an estimate. | The Kish request cleared origin, guests and budget to their unset values. Keep the reset for explicit new trips. |
| GX20 | Two identical destination searches ran in one turn. | The model still proposed both. The agent executed one and reused its result for the other. Both events had equal resolved arguments and results. Keep reuse scoped to the turn and log both proposals. |
| GX03 | A passing response overstated what an empty simulation could establish. | The new response explicitly says live availability is unknown. Retain manual review for claims outside the scoring rules. |

## Checks and limitations

Regrading the 49 current turns from recorded prompts, answers, resolved arguments and tool results reproduced all passes. Reused events were excluded from execution counts and retained for validation. Regenerating both Markdown reports reproduced their contents line by line. The supplemental TM08 and TM09 cost audit returned no findings.

GX mean turn time fell from 2.568 to 2.332 seconds, while the median rose from 2.448 to 2.562 seconds. Two new turns were handled locally. A single run per build cannot establish a general latency improvement.

GX became development data when its failures informed the policy. Before claiming generalization, lock a fresh suite with unseen phrasing and paired counterexamples. Include explicit nightly limits alongside total budgets, dated weather requests, edits that should retain travelers, and similar searches with different arguments that must both execute. Record first-run results before changing the policy. Test live weather separately from the fixed fixture.
