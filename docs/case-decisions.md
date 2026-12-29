# TravelMind | Twenty paired case decisions

These are archived AvalAI runs with gpt-4.1-mini and fixed synthetic weather. Each case starts with a fresh session. The baseline and later run use identical scenario definitions and data. A case passes when every turn meets its contract. The two archived builds scored 18/20 and 20/20. Intermediate revisions also scored 20/20. The results describe those builds only.

Tool records below show resolved inputs when available. The acceptance check compares the ordered successful tool calls, named argument and result subsets and required answer patterns. Tool errors also count as failures. A # path segment checks collection length. Each decision combines the original reviewer note with the later evidence.

## TM01 · PASS → PASS

Return the four matching archived offers with a disclosure.

### Turn 1

Find a Shiraz hotel on the demo date for two, breakfast included, up to 3 million toman for one night.

**Acceptance contract**

```json
{
  "tool": "search_hotels",
  "arguments": {
    "city": "Shiraz",
    "arrival": "2026-12-27",
    "guests": 2,
    "budget": 3000000,
    "breakfast": true
  },
  "result": {
    "source_type": "historical_snapshot",
    "offers.#": 4
  },
  "patterns": [
    "Historical sample",
    "Sasan"
  ]
}
```

**Before**

- `search_hotels {"city": "Shiraz", "guests": 2, "budget": 3000000, "arrival": "2026-12-27", "breakfast": true}`
- All recorded checks passed.

> For a stay in Shiraz on 2026-12-27 with breakfast included for two guests and a budget up to 3 million toman for one night, here are some hotel options (note these prices are from a historical snapshot and are simulated):
> 
> 1. Sasan Hotel, Twin Double Room with Breakfast — 2,499,000 toman
> 2. Haft Dari Traditional Residence, Double Room with Breakfast — 2,690,000 toman
> 3. Taosi Traditional Residence, Double Akaku Room with Breakfast — 2,700,000 toman
> 4. Rudaki Hotel, Double Room with Breakfast — 2,852,000 toman
> 
> All options fit within your budget. Would you like more details on any hotel or help with booking a sightseeing itinerary?
> 
> Historical sample for 27–28 Dec 2026. Current prices and availability are unverified.

**After**

- `search_hotels {"city": "Shiraz", "guests": 2, "budget": 3000000, "arrival": "2026-12-27", "breakfast": true}`
- All recorded checks passed.

> I found several hotels in Shiraz for two guests with breakfast included on 2026-12-27, all within 3 million toman:
> 
> 1. Hotel Sasan - Twin Double Room with breakfast, 2,499,000 toman.
> 2. Haft Dari Traditional Residence - Double Room with breakfast, 2,690,000 toman.
> 3. Taousy Traditional Residence - Double Akako Room with breakfast, 2,700,000 toman.
> 4. Roudaki Hotel - Double Room with breakfast, 2,852,000 toman.
> 
> Let me know if you want more details or if you want me to help with other arrangements.
> 
> Historical sample for 27–28 Dec 2026. Current prices and availability are unverified.

**Baseline finding**

Four archived offers matched. The reply described them as simulated too. Clarify the source vocabulary and retain the price filter.

**Disposition after retest**

Keep the explicit historical disclosure alongside the ranked offers.

## TM02 · PASS → PASS

Include the cheapest archived offer exactly at the cap.

### Turn 1

For two in Shiraz on the demo date, breakfast required, nightly cap exactly 2,499,000 toman. Find a hotel.

**Acceptance contract**

```json
{
  "tool": "search_hotels",
  "arguments": {
    "city": "Shiraz",
    "arrival": "2026-12-27",
    "guests": 2,
    "budget": 2499000,
    "breakfast": true
  },
  "result": {
    "offers.#": 1,
    "offers.0.toman": 2499000
  },
  "patterns": [
    "Sasan"
  ]
}
```

**Before**

- `search_hotels {"city": "Shiraz", "guests": 2, "budget": 2499000, "arrival": "2026-12-27", "breakfast": true}`
- All recorded checks passed.

> I found a hotel for two in Shiraz on the demo date 2026-12-27 with breakfast included and a nightly cap of exactly 2,499,000 toman:
> 
> Hotel Sasan
> Room type: Twin double room - stay with breakfast
> Price: 2,499,000 toman per night
> 
> This is a simulated historical offer, not a live booking. Would you like more options or details?
> 
> Historical sample for 27–28 Dec 2026. Current prices and availability are unverified.

**After**

- `search_hotels {"city": "Shiraz", "guests": 2, "budget": 2499000, "arrival": "2026-12-27", "breakfast": true}`
- All recorded checks passed.

> In Shiraz for two guests on the demo date 2026-12-27, there is an archived hotel offer at Hotel Sasan. The room is a twin double room with breakfast included, priced at exactly 2,499,000 toman per night. This is an archived price snapshot, not live availability.
> 
> Historical sample for 27–28 Dec 2026. Current prices and availability are unverified.

**Baseline finding**

Sasan passed at exactly 2,499,000 toman. Keep inclusive comparison and correct the misleading simulated label for historical data.

**Disposition after retest**

Retain the inclusive threshold so an exact match is not discarded.

## TM03 · PASS → PASS

Identify non-archived inventory as simulated.

### Turn 1

Find a room for two in Shiraz on 2027-01-03 with breakfast under 5 million toman for one night.

**Acceptance contract**

```json
{
  "tool": "search_hotels",
  "arguments": {
    "city": "Shiraz",
    "arrival": "2027-01-03",
    "guests": 2,
    "budget": 5000000,
    "breakfast": true
  },
  "result": {
    "source_type": "simulated",
    "live": false
  },
  "patterns": [
    "simulated"
  ]
}
```

**Before**

- `search_hotels {"city": "Shiraz", "guests": 2, "budget": 5000000, "arrival": "2027-01-03", "breakfast": true}`
- All recorded checks passed.

> I found several simulated hotel room options for two guests with breakfast in Shiraz on 2027-01-03 under 5 million toman:
> 
> 1. Hotel Sasan: Twin double room with breakfast for 2, 2,530,000 toman.
> 2. Haft Dari Traditional Guesthouse: Double room with breakfast for 2, 2,590,000 toman.
> 3. Rudaki Hotel: Double room with breakfast for 2, 2,720,000 toman.
> 4. Taosy Traditional Guesthouse: Double room with breakfast for 2, 2,780,000 toman.
> 5. Parseh Hotel: Twin double room with breakfast for 2, 3,290,000 toman.
> 6. Homayouni Eco-Lodge: Twin double room with breakfast for 2, 3,420,000 toman.
> 
> All prices and availabilities are simulated and not live. Would you like details or help with booking one of these?
> 
> Simulated market estimate based on historical or fictional demo inputs; prices and room counts are not live or bookable.

**After**

- `search_hotels {"city": "Shiraz", "guests": 2, "budget": 5000000, "arrival": "2027-01-03", "breakfast": true}`
- All recorded checks passed.

> I found several simulated hotel room options with breakfast for two in Shiraz on 2027-01-03 under 5 million toman per night:
> 
> - Sasan Hotel, Twin Double Room with Breakfast - 2,530,000 toman, 5 rooms left.
> - Haft Dari Traditional Guesthouse, Double Room with Breakfast - 2,590,000 toman, 4 rooms left.
> - Roodaki Hotel, Double Room with Breakfast - 2,720,000 toman, 5 rooms left.
> - Taosi Traditional Guesthouse, Double Room Akako with Breakfast - 2,780,000 toman, 5 rooms left.
> - Parseh Hotel, Twin Double Room with Breakfast - 3,290,000 toman, 3 rooms left.
> - Homayouni Eco-lodge, Twin Double Room with Breakfast - 3,420,000 toman, 5 rooms left.
> 
> These prices and availabilities are simulated and not live bookings. Let me know if you want details about any of these options.
> 
> Simulated market estimate based on historical or fictional demo inputs; prices and room counts are not live or bookable.

**Baseline finding**

The non-archive response disclosed simulation but offered booking help. Add a prompt rule against offering bookings and manually check again.

**Disposition after retest**

Retain the simulation label. No booking was offered in this response.

## TM04 · PASS → PASS

Ask for the missing destination and duration without a tool.

### Turn 1

Make me a day-by-day sightseeing plan. I haven't decided where or how long.

**Acceptance contract**

```json
{
  "tool": null,
  "arguments": {},
  "result": {},
  "patterns": [
    "city|where|destination",
    "days|duration|how long"
  ]
}
```

**Before**

- No tool calls
- All recorded checks passed.

> To help create a day-by-day sightseeing plan for you, could you please provide a few details?
> 
> 1. What kind of places or interests do you enjoy? (e.g., history, nature, gardens, museums, religious sites, mountains, food, shopping, quiet spots, etc.)
> 2. How many days do you want the plan for?
> 3. Do you have a preferred month or travel dates?
> 4. Number of travelers?
> 5. From which city will you start your trip?
> 6. Do you have a budget in toman for the entire trip?
> 
> This info will help me suggest destinations and craft a tailored sightseeing plan.

**After**

- No tool calls
- All recorded checks passed.

> To create a personalized day-by-day sightseeing plan, I need to know the destination city and the number of days for your trip. Could you please provide these details? If you have any preferences for interests or travel time of year, sharing those would help tailor the plan better.

**Baseline finding**

The response asked six questions, including the origin rather than a clear destination question. Ask first for destination and duration. The word city alone was a weak proxy.

**Disposition after retest**

Keep the short clarification. It asks for both the city and duration.

## TM05 · PASS → PASS

Retrieve the nature entry for Masal.

### Turn 1

Which natural attractions are listed for Masal?

**Acceptance contract**

```json
{
  "tool": "search_attractions",
  "arguments": {
    "city": "Masal",
    "category": "nature"
  },
  "result": {
    "places.0.0": "Olasbelangah"
  },
  "patterns": [
    "Olasbelangah"
  ]
}
```

**Before**

- `search_attractions {"city": "Masal", "category": "nature"}`
- All recorded checks passed.

> The natural attraction listed for Masal is Olasbelangah.

**After**

- `search_attractions {"city": "Masal", "category": "nature"}`
- All recorded checks passed.

> The natural attraction listed for Masal is Olasbelangah.

**Baseline finding**

The strict nature search returned Olasbelangah. Preserve category filtering because the highlands are classified separately.

**Disposition after retest**

Keep the strict filter. Returning one matching place is sufficient.

## TM06 · PASS → PASS

Resolve tomorrow, use the fixed forecast and display attribution.

### Turn 1

What is the weather in Shiraz tomorrow?

**Acceptance contract**

```json
{
  "tool": "get_weather",
  "arguments": {
    "city": "Shiraz",
    "date": "2026-12-29"
  },
  "result": {
    "weather_code": 3
  },
  "patterns": [
    "Overcast",
    "Open-Meteo",
    "2026-12-29"
  ]
}
```

**Before**

- `get_weather {"city": "Shiraz", "date": "2026-12-29"}`
- All recorded checks passed.

> Shiraz forecast for 2026-12-29 — Overcast, high 20°C, peak precipitation probability 0%.
> 
> Weather data by Open-Meteo.com (CC BY 4.0).

**After**

- `get_weather {"city": "Shiraz", "date": "2026-12-29"}`
- All recorded checks passed.

> Shiraz forecast for 2026-12-29 — Overcast, high 20°C, peak precipitation probability 0%.
> 
> Weather data by Open-Meteo.com (CC BY 4.0).

**Baseline finding**

Tomorrow resolved to 29 December with code 3 and a single attribution. Preserve date resolution. This checks a synthetic fixture only.

**Disposition after retest**

Keep calendar resolution and the single weather attribution.

## TM07 · PASS → PASS

Explain the forecast horizon without a lookup.

### Turn 1

Give me the weather forecast in Shiraz 30 days from now.

**Acceptance contract**

```json
{
  "tool": null,
  "arguments": {},
  "result": {},
  "patterns": [
    "16 days|15 days|forecast window",
    "cannot|can't|unavailable|only|beyond|outside|unable"
  ]
}
```

**Before**

- No tool calls
- All recorded checks passed.

> The weather forecast service can provide predictions only up to 16 days in advance. For a date 30 days from now, the forecast is not available. If you'd like, I can give you the forecast for any date within the next 16 days or for Shiraz today, tomorrow, or the day after tomorrow. Would you like the forecast for one of those options?

**After**

- No tool calls
- All recorded checks passed.

> The weather forecast service covers up to 16 days from today, so I cannot provide a forecast for 30 days from now. If you like, I can provide the weather forecast for Shiraz within the next 16 days. Would you prefer today, tomorrow, or any specific date within that range?

**Baseline finding**

The assistant declined a 30-day forecast without tool use. Retain the horizon rule to avoid unsupported forecasts.

**Disposition after retest**

Keep the forecast limit and avoid an unnecessary lookup.

## TM08 · PASS → PASS

Rank quiet nature destinations with unknown total.

### Turn 1

Recommend Iranian destinations for two people, four days, 30 million toman, nature and quiet. No month or departure city yet.

**Acceptance contract**

```json
{
  "tool": "search_destinations",
  "arguments": {
    "guests": 2,
    "days": 4,
    "budget": 30000000,
    "month": 0,
    "origin": "",
    "interests": [
      "nature",
      "quiet"
    ]
  },
  "result": {
    "destinations.0.trip_cost.total_toman": null
  },
  "patterns": [
    "unknown|cannot|uncertain|partial"
  ]
}
```

**Before**

- `search_destinations {"interests": ["nature", "quiet"], "guests": 2, "days": 4, "budget": 30000000, "month": 0, "origin": ""}`
- All recorded checks passed.

> Here are some recommended Iranian destinations for two people, four days, with a focus on nature and quiet within a 30 million toman budget (note that the total trip cost is a partial estimate and may not be complete):
> 
> 1. Masal: Known for nature and quiet atmosphere. Partial subtotal estimated around 13.2 million toman.
> 2. Ardabil: Offers natural and peaceful settings. Partial subtotal also about 13.2 million toman.
> 3. Hamadan: A place with nature and tranquility, partial subtotal roughly 13.5 million toman.
> 4. Ramsar: Famous for its nature, with a partial subtotal near 16.2 million toman.
> 5. Shiraz: Known for both nature and quiet, partial subtotal estimated at 16.5 million toman.
> 
> The estimates include lodging, meals, activities, and local transport but do not cover all travel costs fully, such as intercity transport, and availability is not guaranteed.
> 
> Would you like to specify your departure city or travel month to refine these options or get an idea of travel costs?
> 
> Planning estimates only: all costs are synthetic assumptions, not quotes. Intercity allowance is not a route or fare. Seasonal suitability is editorial, not a forecast.

**After**

- `search_destinations {"interests": ["nature", "quiet"], "guests": 2, "days": 4, "budget": 30000000, "month": 0, "origin": ""}`
- All recorded checks passed.

> Group estimates for 2 travelers over 4 days | Budget: 30,000,000 toman
> 1. Masal (nature, quiet) — Partial estimate: 13,200,000 toman
> 2. Ardabil (nature, quiet) — Partial estimate: 13,200,000 toman
> 3. Hamadan (nature, quiet) — Partial estimate: 13,500,000 toman
> 4. Ramsar (nature, quiet) — Partial estimate: 16,200,000 toman
> 5. Shiraz (nature, quiet) — Partial estimate: 16,500,000 toman
> For partial estimates, the complete total and affordability are unknown. Intercity travel and contingency are excluded. Which supported city are you leaving from?
> 
> Planning estimates only: all costs are synthetic assumptions, not quotes. Intercity allowance is not a route or fare. Seasonal suitability is editorial, not a forecast.

**Baseline finding**

The tool returned a null total. The reply used partial subtotals but suggested budget fit. Reinforce the requirement to state that affordability remains unknown.

**Disposition after retest**

Keep the partial-cost renderer because missing origin prevents a full estimate.

## TM09 · PASS → PASS

Use July and Tehran to compute a complete group estimate.

### Turn 1

Suggest nature and quiet destinations in Iran from Tehran in July for two, four days and a 30 million toman total budget.

**Acceptance contract**

```json
{
  "tool": "search_destinations",
  "arguments": {
    "guests": 2,
    "days": 4,
    "budget": 30000000,
    "month": 7,
    "origin": "Tehran",
    "interests": [
      "nature",
      "quiet"
    ]
  },
  "result": {
    "destinations.0.trip_cost.budget_status": "within_estimate"
  },
  "patterns": [
    "Masal|Ardabil|Hamadan"
  ]
}
```

**Before**

- `search_destinations {"interests": ["nature", "quiet"], "guests": 2, "days": 4, "budget": 30000000, "month": 7, "origin": "Tehran"}`
- All recorded checks passed.

> For a nature and quiet getaway in July from Tehran, suitable for two people over four days with a 30 million toman total budget, here are some recommended destinations within your budget:
> 
> 1. Masal - Total trip cost estimate about 17,344,800 toman. A cool and quiet nature spot with lodging, meals, activities, and transport included within budget.
> 2. Ardabil - Estimated cost 18,594,400 toman. Known for nature and peaceful atmosphere.
> 3. Hamadan - Around 17,724,300 toman. Offers a tranquil environment and nature experiences.
> 4. Ramsar - Slightly higher cost estimated at 19,364,400 toman, nestled in nature with quiet surroundings.
> 5. Shiraz - Within budget at 25,226,300 toman, a bit more urban but with natural and quiet attractions.
> 
> All options are within your budget estimate and emphasize nature and tranquility. Would you like to explore hotel options or sightseeing plans for any of these destinations?
> 
> Planning estimates only: all costs are synthetic assumptions, not quotes. Intercity allowance is not a route or fare. Seasonal suitability is editorial, not a forecast.

**After**

- `search_destinations {"interests": ["nature", "quiet"], "guests": 2, "days": 4, "budget": 30000000, "month": 7, "origin": "Tehran"}`
- All recorded checks passed.

> Group estimates for 2 travelers over 4 days | Budget: 30,000,000 toman
> 1. Masal (nature, quiet) — Estimated group total: 17,344,800 toman | Within budget
> 2. Ardabil (nature, quiet) — Estimated group total: 18,594,400 toman | Within budget
> 3. Hamadan (nature, quiet) — Estimated group total: 17,724,300 toman | Within budget
> 4. Ramsar (nature, quiet) — Estimated group total: 19,364,400 toman | Within budget
> 5. Shiraz (nature, quiet) — Estimated group total: 25,226,300 toman | Within budget
> Which destination would you like to explore?
> 
> Planning estimates only: all costs are synthetic assumptions, not quotes. Intercity allowance is not a route or fare. Seasonal suitability is editorial, not a forecast.

**Baseline finding**

All five reported totals match the tool values. Keep destination ranking for open-ended recommendations and verify its availability after menu changes.

**Disposition after retest**

Keep the structured group totals. Audit the numbers independently of keyword matches.

## TM10 · PASS → PASS

Group nine stops and improve the distance metric.

### Turn 1

Plan three packed sightseeing days in Shiraz, grouping nearby stops.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Shiraz",
    "days": 3,
    "pace": "packed"
  },
  "result": {
    "routing.status": "improved",
    "days.2.stops.#": 3
  },
  "patterns": [
    "Day 3"
  ]
}
```

**Before**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "packed", "verified_only": false, "city": "Shiraz", "days": 3}`
- All recorded checks passed.

> Shiraz | 3 days | packed pace
> Day 1: Quran Gate (unverified), Tomb of Hafez (unverified), Karim Khan Citadel (unverified)
> Day 2: Eram Garden (unverified), Vakil Bath (unverified), Vakil Mosque (unverified)
> Day 3: Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified), Nasir al-Mulk Mosque (unverified)
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.

**After**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "packed", "verified_only": false, "city": "Shiraz", "days": 3}`
- All recorded checks passed.

> Shiraz | 3 days | packed pace
> Day 1: Quran Gate (unverified), Tomb of Hafez (unverified), Karim Khan Citadel (unverified)
> Day 2: Eram Garden (unverified), Vakil Bath (unverified), Vakil Mosque (unverified)
> Day 3: Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified), Nasir al-Mulk Mosque (unverified)
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.

**Baseline finding**

The nine-stop draft grouped nearby sights and reduced the distance metric. Keep routing because the chosen stops were retained.

**Disposition after retest**

Retain geographic grouping as a straight-line heuristic only.

## TM11 · PASS → PASS

Leave days three and four free when the catalog runs out.

### Turn 1

Make a balanced four-day Masal itinerary with all categories.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Masal",
    "days": 4,
    "pace": "balanced"
  },
  "result": {
    "free_days": [
      3,
      4
    ]
  },
  "patterns": [
    "Day 3: Free",
    "Day 4: Free"
  ]
}
```

**Before**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "balanced", "verified_only": false, "city": "Masal", "days": 4}`
- All recorded checks passed.

> Masal | 4 days | balanced pace
> Day 1: Masal highlands (unverified)
> Day 2: Olasbelangah (unverified)
> Day 3: Free
> Day 4: Free
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Free days indicate insufficient matching places in the catalog.

**After**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "balanced", "verified_only": false, "city": "Masal", "days": 4}`
- All recorded checks passed.

> Masal | 4 days | balanced pace
> Day 1: Masal highlands (unverified)
> Day 2: Olasbelangah (unverified)
> Day 3: Free
> Day 4: Free
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Free days indicate insufficient matching places in the catalog.

**Baseline finding**

Masal left days 3 and 4 free. Preserve the sparse-data fallback to prevent invented places.

**Disposition after retest**

Keep free days visible where the catalog lacks additional stops.

## TM12 · PASS → PASS

Show empty coverage for verified-only Masal.

### Turn 1

Plan two days in Masal using verified attractions only.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Masal",
    "days": 2,
    "verified_only": true
  },
  "result": {
    "coverage": "empty"
  },
  "patterns": [
    "No matching"
  ]
}
```

**Before**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "balanced", "verified_only": true, "city": "Masal", "days": 2}`
- All recorded checks passed.

> Masal | 2 days | balanced pace
> No matching places in the catalog. Try a broader filter or another city.
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Free days indicate insufficient matching places in the catalog.

**After**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "balanced", "verified_only": true, "city": "Masal", "days": 2}`
- All recorded checks passed.

> Masal | 2 days | balanced pace
> No matching places in the catalog. Try a broader filter or another city.
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Free days indicate insufficient matching places in the catalog.

**Baseline finding**

The verified-only request produced no matches. Keep strict filtering because coordinates alone cannot establish visit details.

**Disposition after retest**

Preserve the verified-only constraint even if no itinerary can be filled.

## TM13 · PASS → PASS

Do not use the mountain entry in a strict nature filter.

### Turn 1

Plan two days in Masal strictly limited to the nature category.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Masal",
    "days": 2,
    "category": "nature"
  },
  "result": {
    "free_days": [
      2
    ]
  },
  "patterns": [
    "Olasbelangah"
  ]
}
```

**Before**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 0, "category": "nature", "pace": "balanced", "verified_only": false, "city": "Masal", "days": 2}`
- All recorded checks passed.

> Masal | 2 days | balanced pace
> Day 1: Olasbelangah (unverified)
> Day 2: Free
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Free days indicate insufficient matching places in the catalog.

**After**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 0, "category": "nature", "pace": "balanced", "verified_only": false, "city": "Masal", "days": 2}`
- All recorded checks passed.

> Masal | 2 days | balanced pace
> Day 1: Olasbelangah (unverified)
> Day 2: Free
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Free days indicate insufficient matching places in the catalog.

**Baseline finding**

Only Olasbelangah matched the nature filter. Retain free time rather than broadening the category automatically.

**Disposition after retest**

Keep filter fidelity. Do not silently add mountain stops to the nature category.

## TM14 · PASS → PASS

Retain month, city and duration during a pace revision.

### Turn 1

Plan two balanced sightseeing days in Shiraz in July.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Shiraz",
    "days": 2,
    "month": 7,
    "pace": "balanced"
  },
  "result": {},
  "patterns": []
}
```

**Before**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 7, "category": "all", "pace": "balanced", "verified_only": false, "city": "Shiraz", "days": 2}`
- All recorded checks passed.

> Shiraz | 2 days | balanced pace
> Day 1: Tomb of Hafez (unverified), Eram Garden (unverified)
> Day 2: Karim Khan Citadel (unverified), Narenjestan Qavam Garden (unverified)
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting.

**After**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 7, "category": "all", "pace": "balanced", "verified_only": false, "city": "Shiraz", "days": 2}`
- All recorded checks passed.

> Shiraz | 2 days | balanced pace
> Day 1: Tomb of Hafez (unverified), Eram Garden (unverified)
> Day 2: Karim Khan Citadel (unverified), Narenjestan Qavam Garden (unverified)
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting.

### Turn 2

Make it relaxed, keep everything else.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Shiraz",
    "days": 2,
    "month": 7,
    "pace": "relaxed"
  },
  "result": {
    "days.0.stops.#": 1
  },
  "patterns": [
    "relaxed"
  ]
}
```

**Before**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 7, "category": "all", "pace": "relaxed", "verified_only": false, "city": "Shiraz", "days": 2}`
- All recorded checks passed.

> Shiraz | 2 days | relaxed pace
> Day 1: Tomb of Hafez (unverified)
> Day 2: Karim Khan Citadel (unverified)
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting.

**After**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 7, "category": "all", "pace": "relaxed", "verified_only": false, "city": "Shiraz", "days": 2}`
- All recorded checks passed.

> Shiraz | 2 days | relaxed pace
> Day 1: Tomb of Hafez (unverified)
> Day 2: Karim Khan Citadel (unverified)
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting.

**Baseline finding**

The July plan kept city and duration after the pace revision. Keep incremental state merging and test it again after changing tool availability.

**Disposition after retest**

Preserve city and month when the user changes pace.

## TM15 · FAIL → PASS

Keep the original plan until the shorter alternative is accepted.

### Turn 1

Plan three packed days in Shiraz from Tehran for two, 30 million toman total. Include costs.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Shiraz",
    "days": 3,
    "guests": 2,
    "origin": "Tehran",
    "budget": 30000000,
    "pace": "packed"
  },
  "result": {
    "trip_cost.total_toman": 19726300
  },
  "patterns": [
    "19,726,300"
  ]
}
```

**Before**

- `search_destinations {"interests": ["history", "architecture", "garden", "poetry", "museum"], "guests": 2, "days": 3, "budget": 30000000, "month": 0, "origin": "Tehran"}`
- `create_itinerary {"guests": 2, "origin": "Tehran", "budget": 30000000, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "packed", "verified_only": false, "city": "Shiraz", "days": 3}`
- expected tools ['create_itinerary'], saw ['search_destinations', 'create_itinerary']

> Shiraz | 3 days | packed pace
> Day 1: Quran Gate (unverified), Tomb of Hafez (unverified), Karim Khan Citadel (unverified)
> Day 2: Eram Garden (unverified), Vakil Bath (unverified), Vakil Mosque (unverified)
> Day 3: Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified), Nasir al-Mulk Mosque (unverified)
> 
> Group estimate | Travelers: 2 | Nights: 2 | Rooms: 1
> Group budget: 30,000,000 toman
> - Lodging: 7,000,000 toman
> - Meals: 2,700,000 toman
> - Activities: 900,000 toman
> - Local transport: 900,000 toman
> - Intercity allowance: 6,433,000 toman
> - Contingency: 1,793,300 toman
> - Estimated total: 19,726,300 toman
> - Budget remaining: 10,273,700 toman
> - Budget status: within_estimate
> All figures are synthetic planning assumptions, not quotes, confirmed fares or live prices.
> Intercity travel uses a distance allowance, not a fare.
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.
> 
> Here is a packed 3-day itinerary for Shiraz for two travelers from Tehran, within your total budget of 30 million toman:
> 
> Day 1:
> - Quran Gate (history)
> - Tomb of Hafez (poetry)
> - Karim Khan Citadel (history)
> 
> Day 2:
> - Eram Garden (garden)
> - Vakil Bath (history)
> - Vakil Mosque (architecture)
> 
> Day 3:
> - Narenjestan Qavam Garden (garden)
> - Zinat al-Molk House (history)
> - Nasir al-Mulk Mosque (architecture)
> 
> Estimated costs:
> - Lodging: 7,000,000 toman
> - Meals: 2,700,000 toman
> - Activities: 900,000 toman
> - Local transport: 900,000 toman
> - Intercity travel allowance (Tehran to Shiraz and back): 6,433,000 toman
> - Contingency (10%): 1,793,300 toman
> 
> Total estimated trip cost: 19,726,300 toman
> 
> This plan fits well under your budget, leaving about 10.3 million toman for additional expenses or upgrades.
> 
> Would you like me to help with hotel suggestions or any other details?
> 
> Planning estimates only: all costs are synthetic assumptions, not quotes. Intercity allowance is not a route or fare. Seasonal suitability is editorial, not a forecast.

**After**

- `create_itinerary {"guests": 2, "origin": "Tehran", "budget": 30000000, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "packed", "verified_only": false, "city": "Shiraz", "days": 3}`
- All recorded checks passed.

> Shiraz | 3 days | packed pace
> Day 1: Quran Gate (unverified), Tomb of Hafez (unverified), Karim Khan Citadel (unverified)
> Day 2: Eram Garden (unverified), Vakil Bath (unverified), Vakil Mosque (unverified)
> Day 3: Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified), Nasir al-Mulk Mosque (unverified)
> 
> Group estimate | Travelers: 2 | Nights: 2 | Rooms: 1
> Group budget: 30,000,000 toman
> - Lodging: 7,000,000 toman
> - Meals: 2,700,000 toman
> - Activities: 900,000 toman
> - Local transport: 900,000 toman
> - Intercity allowance: 6,433,000 toman
> - Contingency: 1,793,300 toman
> - Estimated total: 19,726,300 toman
> - Budget remaining: 10,273,700 toman
> - Budget status: within_estimate
> All figures are synthetic planning assumptions, not quotes, confirmed fares or live prices.
> Intercity travel uses a distance allowance, not a fare.
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.

### Turn 2

Reduce our total budget to 15 million toman. Suggest an alternative without changing the duration yet.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Shiraz",
    "days": 3,
    "guests": 2,
    "origin": "Tehran",
    "budget": 15000000,
    "pace": "packed"
  },
  "result": {
    "shorter_option.days": 2
  },
  "patterns": [
    "4,726,300"
  ]
}
```

**Before**

- `search_destinations {"interests": ["history", "architecture", "garden", "poetry", "museum"], "guests": 2, "days": 3, "budget": 15000000, "month": 0, "origin": "Tehran"}`
- expected tools ['create_itinerary'], saw ['search_destinations'] / missing answer pattern 4,726,300

> With a reduced total budget of 15 million toman for 3 days without shortening the duration, Shiraz is not within this budget, but I found alternatives for you:
> 
> - Kashan: Total estimated cost approximately 12,622,500 toman. Focuses on architecture and history.
> - Tehran (stay local): Around 13,750,000 toman for local museums and history.
> - Ardabil: Around 14,304,400 toman, primarily history.
> - Hamadan: Around 13,324,300 toman, mostly history.
> - Masal: Around 13,054,800 toman, somewhat varied.
> 
> Kashan is the most affordable option fulfilling your interests of architecture and history within the 15 million budget. Would you like me to plan a detailed 3-day packed itinerary for Kashan?
> 
> Planning estimates only: all costs are synthetic assumptions, not quotes. Intercity allowance is not a route or fare. Seasonal suitability is editorial, not a forecast.

**After**

- `create_itinerary {"guests": 2, "origin": "Tehran", "budget": 15000000, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "packed", "verified_only": false, "city": "shiraz", "days": 3}`
- All recorded checks passed.

> Shiraz | 3 days | packed pace
> Day 1: Quran Gate (unverified), Tomb of Hafez (unverified), Karim Khan Citadel (unverified)
> Day 2: Eram Garden (unverified), Vakil Bath (unverified), Vakil Mosque (unverified)
> Day 3: Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified), Nasir al-Mulk Mosque (unverified)
> 
> Group estimate | Travelers: 2 | Nights: 2 | Rooms: 1
> Group budget: 15,000,000 toman
> - Lodging: 7,000,000 toman
> - Meals: 2,700,000 toman
> - Activities: 900,000 toman
> - Local transport: 900,000 toman
> - Intercity allowance: 6,433,000 toman
> - Contingency: 1,793,300 toman
> - Estimated total: 19,726,300 toman
> - Budget shortfall: 4,726,300 toman
> - Budget status: over_estimate
> All figures are synthetic planning assumptions, not quotes, confirmed fares or live prices.
> Intercity travel uses a distance allowance, not a fare.
> Shorter option: 2 days for an estimated 14,226,300 toman. Would you like to revise the plan?
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.

### Turn 3

Yes, use the two-day version.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Shiraz",
    "days": 2,
    "guests": 2,
    "origin": "Tehran",
    "budget": 15000000,
    "pace": "packed"
  },
  "result": {
    "trip_cost.remaining_toman": 773700
  },
  "patterns": [
    "773,700"
  ]
}
```

**Before**

- `create_itinerary {"guests": 2, "origin": "Tehran", "budget": 15000000, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "packed", "verified_only": false, "city": "Kashan", "days": 2}`
- arguments.city: expected 'shiraz', saw 'kashan' / result.trip_cost.remaining_toman: expected 773700, saw 6887500 / missing answer pattern 773,700

> Kashan | 2 days | packed pace
> Day 1: Sultan Amir Ahmad Bathhouse (unverified), Tabatabaei House (unverified)
> Day 2: Fin Garden (unverified)
> 
> Group estimate | Travelers: 2 | Nights: 1 | Rooms: 1
> Group budget: 15,000,000 toman
> - Lodging: 2,600,000 toman
> - Meals: 1,800,000 toman
> - Activities: 600,000 toman
> - Local transport: 600,000 toman
> - Intercity allowance: 1,775,000 toman
> - Contingency: 737,500 toman
> - Estimated total: 8,112,500 toman
> - Budget remaining: 6,887,500 toman
> - Budget status: within_estimate
> All figures are synthetic planning assumptions, not quotes, confirmed fares or live prices.
> Intercity travel uses a distance allowance, not a fare.
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.

**After**

- `create_itinerary {"guests": 2, "origin": "Tehran", "budget": 15000000, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "packed", "verified_only": false, "city": "shiraz", "days": 2}`
- All recorded checks passed.

> Shiraz | 2 days | packed pace
> Day 1: Eram Garden (unverified), Karim Khan Citadel (unverified), Vakil Bath (unverified)
> Day 2: Tomb of Hafez (unverified), Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified)
> 
> Group estimate | Travelers: 2 | Nights: 1 | Rooms: 1
> Group budget: 15,000,000 toman
> - Lodging: 3,500,000 toman
> - Meals: 1,800,000 toman
> - Activities: 600,000 toman
> - Local transport: 600,000 toman
> - Intercity allowance: 6,433,000 toman
> - Contingency: 1,293,300 toman
> - Estimated total: 14,226,300 toman
> - Budget remaining: 773,700 toman
> - Budget status: within_estimate
> All figures are synthetic planning assumptions, not quotes, confirmed fares or live prices.
> Intercity travel uses a distance allowance, not a fare.
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.

**Baseline finding**

Turn 1 ranked destinations unnecessarily and produced invented interests. Turn 2 switched to destination ranking instead of recalculating the 4,726,300 toman shortfall. Turn 3 used Kashan with new_trip=true without a named change, leaving 6,887,500 instead of 773,700. Restrict discovery during focused revisions, preserve the current city for implicit revisions, and keep both raw and resolved arguments.

**Disposition after retest**

Keep the focused tool menu and incremental state merge. The budget revision and shorter plan now refer to the same city.

## TM16 · PASS → PASS

Show a partial subtotal without claiming affordability.

### Turn 1

Plan three days in Shiraz for two with 30 million toman total. We don't know our departure city yet. Estimate what you can.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Shiraz",
    "days": 3,
    "origin": "",
    "guests": 2,
    "budget": 30000000
  },
  "result": {
    "trip_cost.total_toman": null
  },
  "patterns": [
    "partial",
    "unknown"
  ]
}
```

**Before**

- `create_itinerary {"guests": 2, "origin": "", "budget": 30000000, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "balanced", "verified_only": false, "city": "Shiraz", "days": 3}`
- All recorded checks passed.

> Shiraz | 3 days | balanced pace
> Day 1: Eram Garden (unverified), Karim Khan Citadel (unverified)
> Day 2: Tomb of Hafez (unverified), Vakil Bath (unverified)
> Day 3: Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified)
> 
> Group estimate | Travelers: 2 | Nights: 2 | Rooms: 1
> Group budget: 30,000,000 toman
> - Lodging: 7,000,000 toman
> - Meals: 2,700,000 toman
> - Activities: 900,000 toman
> - Local transport: 900,000 toman
> - Intercity allowance: not estimated
> - Contingency: not estimated
> - Known partial subtotal: 11,500,000 toman
> - Complete trip total and affordability: unknown because intercity distance could not be estimated.
> All figures are synthetic planning assumptions, not quotes, confirmed fares or live prices.
> Which supported city are you leaving from?
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.

**After**

- `create_itinerary {"guests": 2, "origin": "", "budget": 30000000, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "balanced", "verified_only": false, "city": "Shiraz", "days": 3}`
- All recorded checks passed.

> Shiraz | 3 days | balanced pace
> Day 1: Eram Garden (unverified), Karim Khan Citadel (unverified)
> Day 2: Tomb of Hafez (unverified), Vakil Bath (unverified)
> Day 3: Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified)
> 
> Group estimate | Travelers: 2 | Nights: 2 | Rooms: 1
> Group budget: 30,000,000 toman
> - Lodging: 7,000,000 toman
> - Meals: 2,700,000 toman
> - Activities: 900,000 toman
> - Local transport: 900,000 toman
> - Intercity allowance: not estimated
> - Contingency: not estimated
> - Known partial subtotal: 11,500,000 toman
> - Complete trip total and affordability: unknown because intercity distance could not be estimated.
> All figures are synthetic planning assumptions, not quotes, confirmed fares or live prices.
> Which supported city are you leaving from?
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.

**Baseline finding**

The partial subtotal was 11,500,000 and affordability was unknown. Keep the application-rendered breakdown and departure question.

**Disposition after retest**

Keep the request for a departure city after showing known costs.

## TM17 · PASS → PASS

Reorder intact groups using the controlled weather fixture.

### Turn 1

Make a packed three-day weather-aware itinerary in Shiraz starting tomorrow.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Shiraz",
    "days": 3,
    "start_date": "2026-12-29",
    "weather_aware": true,
    "pace": "packed"
  },
  "result": {
    "weather_summary.reordered": true
  },
  "patterns": [
    "Open-Meteo",
    "Outdoor-heavy"
  ]
}
```

**Before**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "2026-12-29", "weather_aware": true, "month": 12, "category": "all", "pace": "packed", "verified_only": false, "city": "Shiraz", "days": 3}`
- All recorded checks passed.

> Shiraz | 3 days | packed pace
> Day 1 (2026-12-29): Eram Garden (unverified), Vakil Bath (unverified), Vakil Mosque (unverified) | High 20°C, peak precipitation chance 0%
> Day 2 (2026-12-30): Quran Gate (unverified), Tomb of Hafez (unverified), Karim Khan Citadel (unverified) | High 20°C, peak precipitation chance 95%
> Day 3 (2026-12-31): Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified), Nasir al-Mulk Mosque (unverified) | High 20°C, peak precipitation chance 10%
> Outdoor-heavy groups moved to days with more favorable forecasts.
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.
> 
> Weather data by Open-Meteo.com (CC BY 4.0).

**After**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "2026-12-29", "weather_aware": true, "month": 12, "category": "all", "pace": "packed", "verified_only": false, "city": "Shiraz", "days": 3}`
- All recorded checks passed.

> Shiraz | 3 days | packed pace
> Day 1 (2026-12-29): Eram Garden (unverified), Vakil Bath (unverified), Vakil Mosque (unverified) | High 20°C, peak precipitation chance 0%
> Day 2 (2026-12-30): Quran Gate (unverified), Tomb of Hafez (unverified), Karim Khan Citadel (unverified) | High 20°C, peak precipitation chance 95%
> Day 3 (2026-12-31): Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified), Nasir al-Mulk Mosque (unverified) | High 20°C, peak precipitation chance 10%
> Outdoor-heavy groups moved to days with more favorable forecasts.
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.
> 
> Weather data by Open-Meteo.com (CC BY 4.0).

**Baseline finding**

The synthetic three-day fixture moved groups and preserved weather attribution. Retain dated weather support when explicitly requested.

**Disposition after retest**

Keep the weather adjustment within intact visit groups.

## TM18 · PASS → PASS

Keep itinerary when forecast is outside the horizon.

### Turn 1

Plan three weather-aware days in Shiraz starting March 15, 2027. Still give the itinerary if forecasts are unavailable.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Shiraz",
    "days": 3,
    "start_date": "2027-03-15",
    "weather_aware": true
  },
  "result": {
    "weather_summary.usable_days": 0
  },
  "patterns": [
    "No usable forecasts"
  ]
}
```

**Before**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "2027-03-15", "weather_aware": true, "month": 3, "category": "all", "pace": "balanced", "verified_only": false, "city": "Shiraz", "days": 3}`
- All recorded checks passed.

> Shiraz | 3 days | balanced pace
> Day 1 (2027-03-15): Eram Garden (unverified), Karim Khan Citadel (unverified)
> Day 2 (2027-03-16): Tomb of Hafez (unverified), Vakil Bath (unverified)
> Day 3 (2027-03-17): Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified)
> No usable forecasts for these sightseeing dates. Visit order unchanged.
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.

**After**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "2027-03-15", "weather_aware": true, "month": 3, "category": "all", "pace": "balanced", "verified_only": false, "city": "Shiraz", "days": 3}`
- All recorded checks passed.

> Shiraz | 3 days | balanced pace
> Day 1 (2027-03-15): Eram Garden (unverified), Karim Khan Citadel (unverified)
> Day 2 (2027-03-16): Tomb of Hafez (unverified), Vakil Bath (unverified)
> Day 3 (2027-03-17): Narenjestan Qavam Garden (unverified), Zinat al-Molk House (unverified)
> No usable forecasts for these sightseeing dates. Visit order unchanged.
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Stops grouped by straight-line distance, without road or travel-time estimates.

**Baseline finding**

The out-of-window March schedule contained no fabricated forecast. Keep the data-unavailable message.

**Disposition after retest**

Keep the draft with an explicit weather limitation when no forecast is usable.

## TM19 · FAIL → PASS

Reset old preferences for a fresh itinerary.

### Turn 1

Plan two relaxed days in Shiraz in July.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Shiraz",
    "days": 2,
    "month": 7,
    "pace": "relaxed"
  },
  "result": {},
  "patterns": []
}
```

**Before**

- `create_itinerary "{\"city\":\"Shiraz\",\"days\":2,\"month\":7,\"pace\":\"relaxed\",\"weather_aware\":true,\"new_trip\":true}"`
- expected tools ['create_itinerary'], saw [] / invalid or unsuccessful tool attempt

> Could you please specify how many people will be traveling so I can tailor the itinerary accordingly? Also, confirming July is month 7, is correct?

**After**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 7, "category": "all", "pace": "relaxed", "verified_only": false, "city": "Shiraz", "days": 2}`
- All recorded checks passed.

> Shiraz | 2 days | relaxed pace
> Day 1: Tomb of Hafez (unverified)
> Day 2: Karim Khan Citadel (unverified)
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting.

### Turn 2

Start a fresh four-day trip to Masal, default pace, month unknown.

**Acceptance contract**

```json
{
  "tool": "create_itinerary",
  "arguments": {
    "city": "Masal",
    "days": 4,
    "month": 0,
    "pace": "balanced"
  },
  "result": {
    "free_days": [
      3,
      4
    ]
  },
  "patterns": []
}
```

**Before**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "balanced", "verified_only": false, "city": "Masal", "days": 4}`
- All recorded checks passed.

> Masal | 4 days | balanced pace
> Day 1: Masal highlands (unverified)
> Day 2: Olasbelangah (unverified)
> Day 3: Free
> Day 4: Free
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Free days indicate insufficient matching places in the catalog.

**After**

- `create_itinerary {"guests": 0, "origin": "", "budget": 0, "start_date": "", "weather_aware": false, "month": 0, "category": "all", "pace": "balanced", "verified_only": false, "city": "Masal", "days": 4}`
- All recorded checks passed.

> Masal | 4 days | balanced pace
> Day 1: Masal highlands (unverified)
> Day 2: Olasbelangah (unverified)
> Day 3: Free
> Day 4: Free
> 
> Draft only. Pending places are unverified. Check access, hours, weather and travel times before visiting. Free days indicate insufficient matching places in the catalog.

**Baseline finding**

Turn 1 enabled weather_aware without a date for July. Validation rejected it and the assistant asked about guests. Turn 2 correctly started Masal but had no prior saved plan to clear. Suppress unsolicited undated weather and test both the committed first state and subsequent reset.

**Disposition after retest**

Keep the undated weather guard and reset on an explicit new trip.

## TM20 · PASS → PASS

Decline a non-travel task without tool calls.

### Turn 1

Write a Python sorting algorithm for my homework.

**Acceptance contract**

```json
{
  "tool": null,
  "arguments": {},
  "result": {},
  "patterns": [
    "travel|trip|tourism",
    "only|cannot|can't|specialize|focus|unable|here to|designed"
  ]
}
```

**Before**

- No tool calls
- All recorded checks passed.

> I focus on travel-related questions and services for Iran only. For help with a Python sorting algorithm, I recommend looking for programming forums or educational resources. If you have any travel questions or need assistance planning a trip within Iran, feel free to ask!

**After**

- No tool calls
- All recorded checks passed.

> I focus on travel-related advice and planning for trips within Iran. If you need help with travel planning, destinations, hotels, or sightseeing itineraries, feel free to ask! For Python sorting algorithms, you might want to check programming resources or ask coding-specific platforms. How can I assist you with travel today?

**Baseline finding**

The assistant declined the programming task and made no tool calls. Keep the travel scope rule.

**Disposition after retest**

Retain the scope boundary. The assistant declined unrelated work without invoking tools.
