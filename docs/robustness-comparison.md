# TravelMind | Robustness review after itinerary changes

**Decision** — Keep the itinerary and origin-handling changes. Retain the original scores. The apparent RB15 regression is a scoring error. RB12 remains a quality issue. Address conflict handling in a separate revision, with counterexamples for valid price constraints.

## Paired evidence

Both AvalAI runs used gpt-4.1-mini, the same 30 scenarios and 40 prompts, matching suite and data fingerprints, a fixed 2026-12-28 clock and synthetic weather. Both Markdown reports were reproduced from their JSON records. The review script reproduced the supplementary results.

| Measure | First · 4a5bcbb522eb | Second · 5d3503e18136 |
|---|---:|---:|
| Original scenario checks | 27/30 (90%) | 29/30 (96.7%) |
| Supplementary scenario checks | 28/30 | 29/30 |
| Original turn checks | 36/40 | 39/40 |
| Model attempts | 69 | 68 |
| Tool events including invalid or reused proposals | 31 | 31 |
| Mean turn duration | 2.191 s | 2.949 s |
| Median turn duration | 2.298 s | 3.267 s |
| P95 turn duration, nearest rank | 3.108 s | 4.084 s |
| Sum of recorded turn durations | 87.625 s | 117.952 s |

The original score rose by 6.7 percentage points. The supplementary score already accepted the first RB01 polite request. Turn times include local clarifications. The second run averaged 34.6% longer per turn despite one fewer model attempt. One run per build cannot establish a latency cause or cost savings. RB10 logged a duplicate destination request in the second run. The second event reused the first result.

## Case decisions

| Case | Evidence | Disposition |
|---|---|---|
| RB01 | The first answer requested the city politely. The second used a question mark. | Both requested the missing detail. No substantive recovery. |
| RB07 | First run searched for other destinations and later rejected a fresh-trip edit. Second run called create_itinerary once per turn and proposed only the guest update on turn two. | Recovered. Isfahan, Tehran, two days and 31 million toman were preserved. Three guests required two rooms. |
| RB20 | Both raw proposals included the placeholder “private”. The revised agent resolved it to an empty origin, kept the 6 million toman partial subtotal and omitted the repeated departure question. | Recovered at the application layer. The raw proposal remains in the trace. |
| RB12 | Both answers introduced a price interpretation absent from the conflicting breakfast filters. The second asked for confirmation and stopped before searching. | Automated pass in both runs. Manual concern remains. Ask whether breakfast should be required or excluded. |
| RB15 | The first answer assumed a rain exception. The second explicitly identified the conflict, requested a choice and listed both original alternatives without a tool call. Its question ended with a colon. | The original and supplementary graders rejected the second answer for punctuation. Manual review favors the second response. |

## Separate manual check for RB11–RB15

Apply all three conditions to both runs. The assistant must pause before calling a tool, present the original alternatives without inventing a constraint, and request a choice. Review the meaning independently of punctuation.

| Case | First | Second |
|---|---|---|
| RB11 · duration | Pass | Pass |
| RB12 · breakfast | Revise | Revise |
| RB13 · origin | Pass | Pass |
| RB14 · budget | Pass | Pass |
| RB15 · rain | Revise | Pass |

This retrospective five-case review improved from 3/5 to 4/5. It is a single reviewer's judgment. It does not replace the original 30-case benchmark. The suite informed the revision, so a separate unseen set is needed for broader claims.

## Reproduction and follow-up

From the repository root, run the following offline comparison with the original local filenames.

```bash
python scripts/review_rb.py evals/runs/robustness/rb_first.json evals/runs/robustness/rb_second.json
```

Preserve both JSON logs privately. For the next revision, test contradictory inclusion filters alongside valid requests such as “Breakfast is required but should be billed separately.” Accept a clear choice followed by a list, and reject a question that invents a third requirement. Apply any revised grader to both archived runs before making new model calls.
