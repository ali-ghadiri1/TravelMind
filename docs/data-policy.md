# TravelMind data policy (v0.4)

## Data classes

| Data | Source | Trust label | Use |
|---|---|---|---|
| City, hotel, room and attraction catalog | Reviewed local CSV snapshot | `historical_observation` / curated | Search and baseline context |
| Hotel prices for 2026-12-27 | Reviewed source observations | `historical_snapshot` | Reproducible historical demo only |
| Hotel prices and room counts for other dates | Deterministic market simulator | `simulated` | Product demo and repeatable evaluation only |
| Weather forecast | Open-Meteo Forecast API | `live_api` | Forecast within supported 16-day window |

Never describe simulated room counts as actual inventory. Never describe historical prices as current. Every hotel result is non-bookable in this prototype.

## Synthetic market model

The simulator derives one eligible room offer per hotel from the lowest reviewed historical observation matching party size and breakfast preference. It applies deterministic factors for Iranian weekend days (Thursday/Friday), broad seasonality, Nowruz peak dates, and a stable date/property-specific demand factor. A deterministic pseudo-random room count is generated for repeatability. The same property, room and date always produce the same result. This model is illustrative, not an econometric forecast and not a claim about real hotel pricing.

## Open-Meteo

TravelMind calls `https://api.open-meteo.com/v1/forecast` without an API key. The free API is for open-source developers and non-commercial use; fair use is requested, and Open-Meteo asks applications exceeding 10,000 requests per day to contact them. Published free quotas are 600 weighted calls/minute, 5,000/hour and 10,000/day. TravelMind caches a city/date response for three hours by default to reduce requests. It requests only one date and a small set of daily variables.

Weather data is licensed under Creative Commons Attribution 4.0 International (CC BY 4.0). Display the attribution `Weather data by Open-Meteo.com` and link to https://open-meteo.com/. If the project becomes commercial, do not assume the free API is permitted; obtain an appropriate commercial licence or self-host a compliant alternative.

Forecasts are only requested for today through 15 days ahead. Historical dates and dates outside that window return an explicit unavailable result. The application does not fabricate a forecast when the provider is unavailable.

## Operational limitations

- Only Shiraz has verified coordinates in this release. Other cities must receive checked coordinates before weather lookup is enabled.
- The current hotel catalog is still a small pilot dataset. Expanding it requires source review, provenance, collection date, and license/terms review.
- Weather API tests use mocked responses. A live API check must be run from the user's machine and may fail because of network restrictions or upstream availability.
- Open-Meteo provides data as-is without a warranty. The free API has no uptime guarantee.
