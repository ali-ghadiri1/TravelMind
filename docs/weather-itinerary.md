# TravelMind 0.8.2 | Weather-aware sightseeing

Replace travelmind/agent.py and travelmind/providers/open_meteo.py. Add
travelmind/services/weather_itinerary.py and tests/test_weather_itinerary.py.
Restart chat. No dependency or database migration is needed.

## Behavior

The create_itinerary tool accepts start_date and weather_aware (default false).
An exact start is required when enabled. The agent resolves English relative
dates in Tehran time and stores the ISO date. The start month supplies the
existing seasonal filter, including for trips crossing a month boundary.
A pace change preserves the date. A new trip resets settings. An empty date
clears the previous date and disables ordering unless explicitly requested.

After geographic grouping, only days with equal stop counts and usable
forecasts can exchange whole groups. Free days and unscored dates stay fixed.
Within-day order and the sum of within-day distances remain unchanged.
The planner uses city-level forecasts. It does not predict mountain weather,
check site access, or guarantee that activities are safe.

## Editorial rule

Outdoor exposure is the count of garden, mountain and nature stops. Other
categories have unknown exposure and may also be outdoors. For a daily high
T in Celsius and peak precipitation probability P in percentage points,
penalty = P + 3 × max(0, 10 − T, T − 30). These are project preferences,
not validated comfort thresholds. Each iteration chooses the pair with the
largest strict decrease in total exposure times penalty. Equal scores retain
order. A finite set of schedules and strictly decreasing cost ensure termination.

## Data flow and limits

Open-Meteo is queried only for active dates from today through today + 15.
A single itinerary execution makes zero or one forecast HTTP request. Cached
city/date records are shared with the single-day weather tool for three hours.
Incomplete responses, dates beyond the horizon and timeouts preserve unscored
days. The trace stores dates, selected weather values, retrieval timestamps,
cache flags and weather_summary. The CLI shows the create_itinerary call.
The internal forecast fetch is not a separate model tool call.

## Verification

    python -m unittest discover -s tests -p 'test_weather_itinerary.py' -v
    python -m unittest discover -s tests -q
    python chat.py --trace

Try "Plan a packed three-day sightseeing trip to Shiraz starting tomorrow.
Use the weather forecast to put outdoor visits on better days." Then try
"Keep the same dates and pace but disable weather adjustments."

The offline fixture starts on 2026-12-30. Synthetic precipitation probabilities
of 0%, 95% and 10% with highs of 20 °C cause the first and second Shiraz
groups to swap. Day three stays fixed. Live results can legitimately retain
the original order. Check that the attribution appears once when data is used.
