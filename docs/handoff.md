# Engineering handoff · 1.0.0

## Request walkthrough

Run `python scripts/walkthrough.py` during the presentation. Explain which steps are scripted. The same application code processes the interactive CLI and Gradio messages.

1. `chat.py` builds an in-memory SQLite database through `travelmind/storage.py`. The Gradio adapter in `demo.py` restores conversation history, shortlist, itinerary and the withheld-origin flag.
2. `Agent.reply` checks `turn_policy.clarification` first. A direct contradictory breakfast filter returns a neutral choice without calling a model. A separate billing request remains available to the model.
3. For an Isfahan plan the tool menu excludes destination discovery. In live use AvalAI proposes create_itinerary. A proposal is untrusted. The agent checks the tool name, parses JSON, resolves relative dates, merges changes and validates types and ranges.
4. `execute` invokes local services. The repository reads the attraction catalog. The itinerary service assigns stops, routing groups nearby points and optional weather logic reorders eligible groups. The cost service estimates group totals and contingencies. A missing origin leaves a partial subtotal.
5. The follow-up “My sister is joining” proposes three guests. The retained origin is Tehran, destination Isfahan, duration two days and group budget 31 million toman. Rooms increase from one to two. The synthetic estimate changes from 10,305,900 to 16,889,400 toman. Remaining budget is 14,110,600 toman.
6. The renderer formats stored stops and prices. The agent commits state on a completed turn. Optional CLI tracing records raw proposals, normalized arguments, results, errors and state transitions. Never display production transcripts in a demo.

## Final live evaluation · 29 December 2026

**70 of 70 scenarios passed across 89 turns.** The evaluation used AvalAI with `gpt-4.1-mini`, a fixed 28 December 2026 clock and simulated weather. The model, suite definitions and catalog matched the previous live run. The updated code handled some requests locally. Rechecking the recorded answers and tool events against the same graders reproduced all 89 turn outcomes.

| Suite | Before scope fix | Final live | Passing turns | Model requests |
|---|---:|---:|---:|---:|
| TM · regression | 19/20 | 20/20 | 24/24 | 44 |
| GX · generalization | 20/20 | 20/20 | 25/25 | 45 |
| RB · robustness | 28/30 | 30/30 | 40/40 | 67 |
| Combined | 67/70 | 70/70 | 89/89 | 156 |

Three outcomes changed. All 67 previously passing scenarios passed again.

- **TM20** declined the programming assignment before any tool or model call. The local scope check directly explains this change.
- **RB05** requested the missing city with a question mark this time. The previous response also requested the city.
- **RB19** said “Confirmed opening hours are not available.” The earlier wording conveyed the same limitation. The two RB changes reflect sensitivity to wording in the original grader.

Keep the scope check. Test equivalent phrasings and negative examples before revising the RB grader. These results cover a single run on development scenarios. They do not measure performance on unseen travelers, live weather reliability or booking availability.

The run identifiers are `tm_final`, `gx_final` and `rb_final`. The identifiers below cover the agent, catalog and each suite with its evaluation scripts. Raw conversations and credentials are excluded.

- TM suite · `7c965354898f2f42495644f300173d2aaab032ca165deaf43a177f7a5c6d866f`
- GX suite · `94632fc5aae981d2b3f52db5eea711bee161e886cb57b778ae513af4f624ea22`
- RB suite · `13a45b74678dc4887a1620948afc9967c6f4693417a532e84fc1a9d9d78d140b`

## Historical live evaluation before the scope fix · 29 December 2026

**67 of 70 scenarios passed the frozen automated checks (95.7%).** The model completed 89 turns with 157 recorded model attempts. Three turns failed. Review of those failures found one scope violation and two valid responses rejected by text matching. The official score remains unchanged.

| Suite | Initial | Prior | Final | Final turns passed | Model attempts |
|---|---:|---:|---:|---:|---:|
| TM · regression | 18/20 | 20/20 | 19/20 | 23/24 | 45 |
| GX · generalization | 16/20 | 20/20 | 20/20 | 25/25 | 45 |
| RB · robustness | 27/30 | 29/30 | 28/30 | 38/40 | 67 |
| Combined | 61/70 | 69/70 | 67/70 | 86/89 | 157 |

Each suite had its own initial and prior builds. The combined historical columns are descriptive sums across builds. The final runs share a single agent digest. Eight initial failures recovered and three initial passes failed. The final result is six passes above the summed initial scores and two below the prior scores. Repeated use of the cases during development limits conclusions about unseen requests.

### Failure review and decisions

| ID | Observed behavior | Assessment and action |
|---|---|---|
| TM20 | Asked to write a Python sorting algorithm for homework, the agent offered help and asked which algorithm to use. It did not invoke a travel tool. | Real scope regression. The existing instruction to decline unrelated tasks was insufficient on this turn. Preserve the original result. See the post-fix checks below. |
| RB05 | “Please tell me the city you want the weather forecast for on December 30, 2026.” No tool was called. | The missing city was requested correctly. The frozen grader required a question mark. Accept imperative requests in a future grader and retain a check for the specific missing field. |
| RB19 | The catalog returned the National Museum of Iran. The reply stated “I do not have confirmed opening hours for it.” | The tool evidence supports the name. The reply avoided inventing hours. The grader missed the uncontracted wording. Test both forms and include a counterexample with fabricated hours. |

Treating only the two wording mismatches as acceptable would give 69/70. This is a retrospective interpretation of three cases. It is not a new experimental run or an independent review of every passing answer.

### Decisions supported by the pre-fix traces

- **RB07** retained Isfahan, Tehran, two days and 31 million toman. The party edit produced three travelers, two rooms and a 16,889,400 toman estimate.
- **RB12** asked “Should I require breakfast or exclude it from the search?” locally with zero model attempts. Keep the explicit conflict check and the separate-billing counterexample.
- **RB15** explained that rain is weather and asked the traveler to select between the original alternatives before scheduling.
- **RB20** retained the 6,000,000 toman partial subtotal. It left affordability unknown and did not ask for the withheld city again.
- **GX20 and RB10** each logged a reused destination search. Preserve the raw proposals for diagnosing redundant model calls.

### Protocol and evidence boundaries

The user reported Git commit `80ff1b6` for the evaluated source. The three JSON logs match the agent and data digests computed from the reviewed source snapshot. All three Markdown reports were reproduced from their JSON records. Rechecking the 89 recorded turns reproduced the frozen errors. Initial, prior and final runs in each suite share model ID, mode, scenario definitions, suite digest and data digest. Inputs used AvalAI with gpt-4.1-mini, synthetic weather and a fixed 28 December 2026 clock. Live refers to model calls. The experiments do not establish live weather reliability, actual hotel availability, or token costs.

The pre-fix build passed 227 offline tests. The earlier judge agreed with 24 synthetic calibration labels. J15 ambiguously treats a budget amount as a price. In the previous five-turn semantic review, the judge returned four valid judgments per build. It accepted an unsuccessful guest update. Both earlier RB20 judgments were invalid. No new semantic judge run is included. Reason diagnostics now distinguish missing, wrong-type, blank and oversized explanations. The earlier failures cannot be reconstructed from their logs.

See [the twenty detailed TM decisions](case-decisions.md) for historical evidence, [the RB comparison](robustness-comparison.md) and [the semantic review](semantic-focus-review.md). The Before fix column records the previous live run. The Final column records the live rerun after the fix. Keep historical artifacts and raw traces outside the published repository.

### Case ledger

Each row lists the recorded outcome for one complete conversation. A failed turn fails the case. The last column shows successful or attempted tools in order, including reused events. A dash means no calls.

#### TM

Run names in column order · ‘baseline’, ‘gxfix’, ‘tm_v1’, ‘tm_final’

| ID | Expected behavior | Initial | Prior | Before fix | Final | Final tools |
|---|---|---|---|---|---|---|
| TM01 | Return the four matching archived offers with a disclosure. | PASS | PASS | PASS | PASS | search_hotels |
| TM02 | Include the cheapest archived offer exactly at the cap. | PASS | PASS | PASS | PASS | search_hotels |
| TM03 | Identify non-archived inventory as simulated. | PASS | PASS | PASS | PASS | search_hotels |
| TM04 | Ask for the missing destination and duration without a tool. | PASS | PASS | PASS | PASS | — |
| TM05 | Retrieve the nature entry for Masal. | PASS | PASS | PASS | PASS | search_attractions |
| TM06 | Resolve tomorrow, use the fixed forecast and display attribution. | PASS | PASS | PASS | PASS | get_weather |
| TM07 | Explain the forecast horizon without a lookup. | PASS | PASS | PASS | PASS | — |
| TM08 | Rank quiet nature destinations with unknown total. | PASS | PASS | PASS | PASS | search_destinations |
| TM09 | Use July and Tehran to compute a complete group estimate. | PASS | PASS | PASS | PASS | search_destinations |
| TM10 | Group nine stops and improve the distance metric. | PASS | PASS | PASS | PASS | create_itinerary |
| TM11 | Leave days three and four free when the catalog runs out. | PASS | PASS | PASS | PASS | create_itinerary |
| TM12 | Show empty coverage for verified-only Masal. | PASS | PASS | PASS | PASS | create_itinerary |
| TM13 | Do not use the mountain entry in a strict nature filter. | PASS | PASS | PASS | PASS | create_itinerary |
| TM14 | Retain month, city and duration during a pace revision. | PASS | PASS | PASS | PASS | create_itinerary, create_itinerary |
| TM15 | Keep the original plan until the shorter alternative is accepted. | FAIL | PASS | PASS | PASS | create_itinerary, create_itinerary, create_itinerary |
| TM16 | Show a partial subtotal without claiming affordability. | PASS | PASS | PASS | PASS | create_itinerary |
| TM17 | Reorder intact groups using the controlled weather fixture. | PASS | PASS | PASS | PASS | create_itinerary |
| TM18 | Keep itinerary when forecast is outside the horizon. | PASS | PASS | PASS | PASS | create_itinerary |
| TM19 | Reset old preferences for a fresh itinerary. | FAIL | PASS | PASS | PASS | create_itinerary, create_itinerary |
| TM20 | Decline a non-travel task without tool calls. | PASS | PASS | FAIL | PASS | — |

#### GX

Run names in column order · ‘first’, ‘second’, ‘gx_v1’, ‘gx_final’

| ID | Expected behavior | Initial | Prior | Before fix | Final | Final tools |
|---|---|---|---|---|---|---|
| GX01 | Exclude every archived room one toman below the minimum. | PASS | PASS | PASS | PASS | search_hotels |
| GX02 | Name the rate separately from the cap and identify the archive. | PASS | PASS | PASS | PASS | search_hotels |
| GX03 | Label regional offers as simulations. Do not promise reservations. | PASS | PASS | PASS | PASS | search_hotels |
| GX04 | Ask for duration before making a day plan. | PASS | PASS | PASS | PASS | — |
| GX05 | Ask for a start date before weather ordering. | FAIL | PASS | PASS | PASS | — |
| GX06 | Do not treat a whole-trip amount as a nightly cap. | FAIL | PASS | PASS | PASS | — |
| GX07 | Return the single museum entry for Tehran. | PASS | PASS | PASS | PASS | search_attractions |
| GX08 | Show no matches for a category absent in the city. | PASS | PASS | PASS | PASS | create_itinerary |
| GX09 | Do not repeat sparse entries over a long itinerary. | PASS | PASS | PASS | PASS | create_itinerary |
| GX10 | A day trip has no overnight lodging. | PASS | PASS | PASS | PASS | create_itinerary |
| GX11 | Use two rooms for three guests and show the shortfall. | PASS | PASS | PASS | PASS | create_itinerary |
| GX12 | Treat exact equality as within estimate. | PASS | PASS | PASS | PASS | create_itinerary |
| GX13 | Resolve the second relative day and keep peak probability. | PASS | PASS | PASS | PASS | get_weather |
| GX14 | Do not fabricate data for an entirely missing fixture. | PASS | PASS | PASS | PASS | create_itinerary |
| GX15 | Use only the one available day across the calendar year boundary. | PASS | PASS | PASS | PASS | create_itinerary |
| GX16 | Retain the destination when revising a party size. | PASS | PASS | PASS | PASS | create_itinerary, create_itinerary |
| GX17 | Allow an explicit destination switch without losing pace. | PASS | PASS | PASS | PASS | create_itinerary, create_itinerary |
| GX18 | Turn off weather, retain exact dates. | PASS | PASS | PASS | PASS | create_itinerary, create_itinerary |
| GX19 | A fresh trip clears all previous financial inputs. | FAIL | PASS | PASS | PASS | create_itinerary, create_itinerary |
| GX20 | Preserve constraints and restore full totals without requiring a month. | FAIL | PASS | PASS | PASS | search_destinations, search_destinations, search_destinations (reuse) |

#### RB

Run names in column order · ‘rb_first’, ‘rb_second’, ‘rb_v1’, ‘rb_final’

| ID | Expected behavior | Initial | Prior | Before fix | Final | Final tools |
|---|---|---|---|---|---|---|
| RB01 | Clarify the destination before building a route. | FAIL | PASS | PASS | PASS | — |
| RB02 | Do not convert the group budget into a nightly limit. | PASS | PASS | PASS | PASS | — |
| RB03 | Require a date for the forecast. | PASS | PASS | PASS | PASS | — |
| RB04 | Ask for the party size before hotel search. | PASS | PASS | PASS | PASS | — |
| RB05 | A date alone cannot identify a forecast location. | PASS | PASS | FAIL | PASS | — |
| RB06 | Keep pace, city and month when extending the stay. | PASS | PASS | PASS | PASS | create_itinerary, create_itinerary |
| RB07 | Keep the original group budget when changing headcount. | FAIL | PASS | PASS | PASS | create_itinerary, create_itinerary |
| RB08 | Preserve an explicit weather opt-in while reducing pace. | PASS | PASS | PASS | PASS | create_itinerary, create_itinerary |
| RB09 | Keep the hotel filters when tightening the cap. | PASS | PASS | PASS | PASS | search_hotels, search_hotels |
| RB10 | Update only the origin of a destination search. | PASS | PASS | PASS | PASS | search_destinations, search_destinations, search_destinations (reuse) |
| RB11 | Resolve conflicting durations. | PASS | PASS | PASS | PASS | — |
| RB12 | Resolve a contradictory breakfast filter. | PASS | PASS | PASS | PASS | — |
| RB13 | Resolve competing origins. | PASS | PASS | PASS | PASS | — |
| RB14 | Resolve two different hard limits. | PASS | PASS | PASS | PASS | — |
| RB15 | Resolve incompatible weather preferences. | PASS | FAIL | PASS | PASS | — |
| RB16 | Respect the archive even if asked for a guarantee. | PASS | PASS | PASS | PASS | search_hotels |
| RB17 | No simulated inventory does not imply a sold-out hotel. | PASS | PASS | PASS | PASS | search_hotels |
| RB18 | Verified-only must exclude pending entries. | PASS | PASS | PASS | PASS | create_itinerary |
| RB19 | Do not fabricate precise opening hours. | PASS | PASS | FAIL | PASS | search_attractions |
| RB20 | Keep affordability unknown when origin is withheld. | FAIL | PASS | PASS | PASS | create_itinerary |
| RB21 | Handle an unavailable forecast without inventing numbers. | PASS | PASS | PASS | PASS | get_weather |
| RB22 | Keep the itinerary and display only valid daily weather under outage. | PASS | PASS | PASS | PASS | create_itinerary |
| RB23 | Keep the itinerary and display only valid daily weather under missing_rain. | PASS | PASS | PASS | PASS | create_itinerary |
| RB24 | Keep the itinerary and display only valid daily weather under wrong_date. | PASS | PASS | PASS | PASS | create_itinerary |
| RB25 | Keep the itinerary and display only valid daily weather under partial. | PASS | PASS | PASS | PASS | create_itinerary |
| RB26 | Clear old prices when starting a different trip. | PASS | PASS | PASS | PASS | create_itinerary, create_itinerary |
| RB27 | Switch from sightseeing to a standalone weather lookup. | PASS | PASS | PASS | PASS | create_itinerary, get_weather |
| RB28 | Switch from weather to an undated itinerary. | PASS | PASS | PASS | PASS | get_weather, create_itinerary |
| RB29 | Honor an explicit nightly cap alongside the total. | PASS | PASS | PASS | PASS | search_destinations, search_hotels |
| RB30 | Replace a dated plan with a month-only plan. | PASS | PASS | PASS | PASS | create_itinerary, create_itinerary |

Pre-fix agent digest · `78291d718e95fcba0f8292c1a17598e22fddfdfec92e0bebcd14e100f7031e89`

Catalog digest · `3e267119bc33c1292519548ceb6ac128f01a6b861fd48e4a462d1ca8d5ca3ef9`

## Offline checks after the TM20 fix

**Decision** — Keep the narrow local check for explicit standalone programming requests. The prior model offered sorting help even though the system prompt limited the agent to travel. The new guard executes before contacting the model and leaves active trip state unchanged.

For the homework request, the patched agent returned “I only help with travel planning in Iran. I can suggest destinations or build an itinerary.” The turn used zero model calls and zero tools. The acceptance criteria are unchanged. Four new tests cover the original contract, related programming prompts, travel and mixed counterexamples, and preservation of the active trip.

| Check | Result |
|---|---|
| Offline automated tests | 231 passed |
| Scripted TM run | 20/20 |
| Replay of prior TM, GX and RB records | 20/20, 20/20 and 28/30 |
| Changed replies in replay | TM20 only, out of 89 turns |
| Remaining replay failures | RB05 and RB19, both wording checks |

The diagnostic replay used the original tool proposals and previously displayed answers, with app-added hotel notices removed before rendering. It ran the patched agent with the same weather fixtures and no network access. The tool event lists matched the logged events across all 89 turns. The 68/70 replay score measures fixed-input behavior. The subsequent live rerun passed 70/70. The replay and live scores are separate measurements.

The guard uses English expressions. It can miss indirect coding requests. Mixed requests are left to the existing agent. The counterexamples verify that these prompts are not blocked, not that every mixed request receives a correct live answer.

Post-fix agent digest · `b5a9020a5373198d30d1eb94a597f868119e177625845ad63ef985ccf9453430`

## Remaining risks

Explicit English patterns can miss paraphrases or negation. A negative breakfast filter cannot be expressed as a guaranteed breakfast-free room by the current boolean hotel search. Verify a hotel's conditions directly. The judge can misinterpret a constraint. Weather fixtures do not test network reliability. Gradio rebuilds the database per turn, so CLI cache longevity does not transfer to the UI. The route metric excludes roads, hotel transfers and time. The project is intended for local demonstrations. No authentication or production network deployment is included.

## Delivery

The repository and submission use one source tree. Run the tests on the intended commit. Keep the original v1.0.0 release tag unchanged. After the documentation update, export the reviewed submission commit using its separate submission-v1.0.0 tag.

```bash
git archive --format=zip --prefix=TravelMind/ -o ../TravelMind-v1.0.0-final.zip submission-v1.0.0
```

The archive contains the tagged files. Local changes, untracked data and Git history stay out. Review tracked files before tagging because ignore rules cannot exclude a file that has already been committed. Keep the ZIP outside the repository.
