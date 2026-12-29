# TravelMind

An English-speaking travel advisor for people planning domestic trips in Iran. Compare destinations, adjust a shared budget and turn a chosen city into a daily sightseeing plan. The advisor does not book rooms or sell tickets.

## Start here

Use Python 3.12 and run commands from the extracted project root. The source tree includes the data and schema. Use the root directly, without installing the project as a wheel.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "python-dotenv>=1.0,<2"
python scripts/walkthrough.py
python -m unittest discover -s tests -q
```

The walkthrough uses scripted proposals and the real SQLite catalog, itinerary planner and cost calculations. It requires no API key. Watch the second turn keep the city and budget while changing two guests to three. The final turn handles a contradictory breakfast request locally.

## Interactive use

```bash
cp -n .env.example .env
chmod 600 .env
```

Set AVALAI_API_KEY in .env. Keep it private. AVALAI_MODEL selects the travel agent. AVALAI_JUDGE_MODEL is only used for optional evaluations. A chat turn may send up to four paid requests including messages and tool results to AvalAI. Weather lookups send coordinates to Open-Meteo. The non-commercial weather integration attributes [Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

```bash
python chat.py
```

Use /reset to start a new session and /exit to quit. For the optional browser UI run the following and open http://127.0.0.1:7860 on the same machine.

```bash
python -m pip install -r requirements-demo.txt
python demo.py
```

The UI resets with **New trip**. The CLI keeps an in-memory database for the session. Gradio reconstructs the database each turn and carries forward serializable state. The chat context retains the last four turns. A withheld origin affects planning only. It does not erase previously sent messages.

## Evidence and presentation

On 29 December 2026, the final AvalAI evaluation passed **70/70 scenarios across 89 turns** (TM 20/20, GX 20/20, RB 30/30). The previous live run passed 67/70. A local scope check fixed one failure. Two previously valid answers matched the text grader after their wording changed. These runs use fixed weather fixtures and development scenarios.

- [Case decisions](docs/case-decisions.md) contains all 20 core cases with user inputs, acceptance checks, recorded tool calls, replies, findings and decisions before and after revision.
- [Engineering review](docs/handoff.md) follows one request through the code and compares the live runs, offline replay and local tests. It includes a 70-case ledger, tool events and limitations.
- [Robustness comparison](docs/robustness-comparison.md) describes the two live robustness runs and manual conflict checks.
- [Semantic evaluation](docs/semantic-judge.md) explains the optional judge. Earlier review notes document the builds under test at the time.

## Reproduce the offline checks

```bash
python scripts/evaluate.py --run offline_v1
python scripts/generalization.py
python scripts/robustness.py
python scripts/semantic_judge.py
python scripts/check_coordinates.py
python scripts/compare_routes.py --city Shiraz --days 3 --pace packed
```

The first command uses scripted model replies. The next three check contracts or input structure. None measures a live model. Results under evals/runs are private working files. Use a fresh run name after modifying code or data. For an optional paid rerun use the corresponding script with --live and a new --run name. Inspect the cost limits before starting. Never use private conversations for these experiments.

## Data and limits

The catalog covers 15 cities. Only 41 of 51 attraction records have sourced reference coordinates. The planner groups stops by straight-line distance when possible. Check road access, hours and travel times separately. Sparse matches can leave free days. The Shiraz hotel archive covers 27–28 December 2026. Other dates use simulated inventory where supported. No offer confirms availability. Costs are synthetic group estimates in toman. The live forecast window covers today through day 15 inclusive. The evaluation clock is fixed to 28 December 2026.

Use python chat.py --trace only with synthetic input. Full messages, tool data and session state can be saved locally. Keep .env, traces, raw evaluation logs and databases out of submissions.
