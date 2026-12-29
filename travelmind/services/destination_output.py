"""Render selected tool facts without allowing a second monetary summary."""
from .itinerary import _LABELS

HOTELS = {
    "هتل آپارتمان پارمیس": "Parmis Apartment Hotel", "اقامتگاه سنتی سیمرغ": "Simorgh Residence",
    "بوم‌گردی سرای همایونی": "Homayouni Eco-Lodge", "اقامتگاه سنتی هفت دری": "Haft Dari Residence",
    "هتل بین الحرمین": "Beynol Harameyn Hotel", "اقامتگاه سنتی طاوسی": "Taousi Residence",
    "هتل گل افرا": "Gol Afra Hotel", "هتل ساسان": "Sasan Hotel", "هتل پارسه": "Parseh Hotel",
    "هتل رودکی": "Roodaki Hotel", "اقامتگاه سنتی سوریاس": "Sourias Residence",
}


def money(value):
    if type(value) is not int or value < 0:
        raise ValueError("Expected a nonnegative integer in toman")
    return f"{value:,} toman"


def shortlist(args, result):
    rows = result["destinations"]
    if not rows:
        return "No matching destinations in this search. Try fewer days or a different budget."
    travelers = "traveler" if args["guests"] == 1 else "travelers"
    days = "day" if args["days"] == 1 else "days"
    title = f"Group estimates for {args['guests']} {travelers} over {args['days']} {days}"
    if args["budget"]:
        title += " | Budget: " + money(args["budget"])
    lines = [title]
    partial = False
    for i, row in enumerate(rows, 1):
        cost = row["trip_cost"]
        total = cost["total_toman"]
        tags = ", ".join(tag.replace("_", " ") for tag in row["matched"])
        label = f"{i}. {row['city']}" + (f" ({tags})" if tags else "")
        if total is None:
            partial = True
            amount = "Partial estimate: " + money(cost["partial_subtotal_toman"])
        else:
            amount = "Estimated group total: " + money(total)
            status = cost["budget_status"]
            if status == "within_estimate":
                amount += " | Within budget"
            elif status == "over_estimate":
                amount += " | Over budget"
            else:
                amount += " | Budget fit unknown"
        lines.append(f"{label} — {amount}")
    if partial:
        lines.append("For partial estimates, the complete total and affordability are unknown. "
                     "Intercity travel and contingency are excluded. "
                     "Which supported city are you leaving from?")
    elif all(row["trip_cost"]["budget_status"] == "over_estimate" for row in rows):
        lines.append("All listed estimates exceed the budget. Would you consider a shorter trip?")
    elif not args["budget"]:
        lines.append("What is your total group budget in toman?")
    else:
        lines.append("Which destination would you like to explore?")
    return "\n".join(lines)


def destination_turn(trace, render_plan):
    """Compose all successful tool sections on turns containing a shortlist."""
    parts = []
    for name, args, data in trace:
        if name == "search_destinations":
            parts.append(shortlist(args, data))
        elif name == "create_itinerary":
            parts.append(render_plan(data))
        elif name == "search_attractions":
            places = [_LABELS.get(place, place) for place, _ in data["places"]]
            parts.append("Attractions: " + (", ".join(places) or "No matches."))
        elif name == "search_hotels":
            kind = "Archived" if data["source_type"] == "historical_snapshot" else "Simulated"
            lines = [f"{kind} room estimates for {args['city']} on {data['arrival']}"]
            for offer in data["offers"]:
                hotel = HOTELS.get(offer["hotel"], offer["hotel"])
                lines.append(f"- {hotel}: {money(offer['toman'])}")
            parts.append("\n".join(lines) if data["offers"] else "No matching rooms.")
        elif name == "get_weather" and "error" in data:
            parts.append("Forecast unavailable for the requested date.")
        # The existing weather renderer adds successful forecasts and credit.
    return "\n\n".join(parts)
