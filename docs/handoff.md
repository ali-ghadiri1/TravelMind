# Engineering handoff · 1.0.0

## Request walkthrough

Run `python scripts/walkthrough.py` during the presentation. Explain which steps are scripted. The same application code processes the interactive CLI and Gradio messages.

1. `chat.py` builds an in-memory SQLite database through `travelmind/storage.py`. The Gradio adapter in `demo.py` restores conversation history, shortlist, itinerary and the withheld-origin flag.
2. `Agent.reply` checks `turn_policy.clarification` first. A direct contradictory breakfast filter returns a neutral choice without calling a model. A separate billing request remains available to the model.
3. For an Isfahan plan the tool menu excludes destination discovery. In live use AvalAI proposes create_itinerary. A proposal is untrusted. The agent checks the tool name, parses JSON, resolves relative dates, merges changes and validates types and ranges.
4. `execute` invokes local services. The repository reads the attraction catalog. The itinerary service assigns stops, routing groups nearby points and optional weather logic reorders eligible groups. The cost service estimates group totals and contingencies. A missing origin leaves a partial subtotal.
5. The follow-up “My sister is joining” proposes three guests. The retained origin is Tehran, destination Isfahan, duration two days and group budget 31 million toman. Rooms increase from one to two. The synthetic estimate changes from 10,305,900 to 16,889,400 toman. Remaining budget is 14,110,600 toman.
6. The renderer formats stored stops and prices. The agent commits state on a completed turn. Optional CLI tracing records raw proposals, normalized arguments, results, errors and state transitions. Never display production transcripts in a demo.

## Evaluation ledger

| Run | Before | Later | Interpretation |
|---|---:|---:|---|
| TM · 20 cases | 18 | 20 | Two failures in itinerary updates and reset recovered |
| GX · 20 cases | 16 | 20 | Clarification, pricing reset and duplicate tool execution improved |
| RB · 30 cases, frozen checks | 27 | 29 | RB15 failed on punctuation despite a neutral reply |
| RB · separate offline audit | 26 | 29 | Two failures and two review flags became zero failures and one review flag |
| Semantic judge · five selected turns | 3/4 valid | 4/4 valid | Both RB20 judgments were invalid. Coverage was 80% in each run |

The judge agreed with 24 synthetic calibration labels. J15 ambiguously treats a budget amount as a price. The judge also accepted an unsuccessful guest update in the archived RB07 run. Retain deterministic state and tool assertions. Never combine these different evaluation units into one accuracy figure.

## Current changes and evidence boundary

The release fixes the direct RB12 contradiction locally and preserves an explicit origin opt-out across Gradio turns. Changes to reason diagnostics distinguish missing, wrong type, blank and oversized explanations. The judge asks for a shorter reason and retains the 400-character validation cap. The exact causes of the two historical invalid replies are unknown. No historical judgment was rewritten.

The release was checked with Python 3.12.16 on 227 offline tests, 20 scripted TM cases, 22 GX tool contracts, 30 RB scenarios with 40 turns and 27 locally rendered answers, and 24 calibration inputs. Automated checks exercise Gradio's response function separately from its visual UI. Earlier model runs are historical. The revised build has no fresh paid model score. Before claiming a live improvement rerun all three agent suites with the same model, frozen calendar and scenario definitions. Use distinct names such as tm_v1, gx_v1 and rb_v1. Record failures and keep run artifacts private.

## Remaining risks

Explicit English patterns can miss paraphrases or negation. A negative breakfast filter cannot be expressed as a guaranteed breakfast-free room by the current boolean hotel search. Verify a hotel's conditions directly. The judge can misinterpret a constraint. Weather fixtures do not test network reliability. Gradio rebuilds the database per turn, so CLI cache longevity does not transfer to the UI. The route metric excludes roads, hotel transfers and time. The project is intended for local demonstrations. No authentication or production network deployment is included.

## Delivery

The repository and submission use one source tree. Run the tests on the intended commit. After tagging it and confirming that the tag points to that commit, export from the repository root.

```bash
git archive --format=zip --prefix=TravelMind/ -o ../TravelMind-v1.0.0.zip v1.0.0
```

The archive contains the tagged files. Local changes, untracked data and Git history stay out. Review tracked files before tagging because ignore rules cannot exclude a file that has already been committed. Keep the ZIP outside the repository.
