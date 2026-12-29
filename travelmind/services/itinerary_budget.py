"""Estimate an entire group's draft itinerary using destination pricing rules."""
from .budget import estimate, format_breakdown


def attach_cost(db, plan, *, guests, origin, budget):
    """Attach structured costs, leaving the requested schedule unchanged."""
    if not (guests or origin or budget):
        return
    if not guests:
        plan["cost_question"] = "How many people are traveling, including you?"
        return
    city = plan["city"]
    days = len(plan["days"])
    rooms = (guests + 1) // 2
    row = db.execute("SELECT room_base_toman FROM destination_profiles WHERE city=?",
                     (city,)).fetchone()
    if not row and days > 1:
        plan["cost_question"] = "No lodging baseline is available for this city. Trip cost unknown."
        return
    rate = row[0] if row else 0
    known = db.execute(
        "SELECT slug FROM cities WHERE (lower(slug)=? OR name=?) "
        "AND latitude IS NOT NULL AND longitude IS NOT NULL",
        (origin.casefold(), origin),
    ).fetchone()
    destination = db.execute(
        "SELECT 1 FROM cities WHERE slug=? AND latitude IS NOT NULL AND longitude IS NOT NULL",
        (city,),
    ).fetchone()

    def quote(length):
        lodging = rate * rooms * (length - 1)
        return estimate(db, city, known[0] if known and destination else "",
                        guests, length, lodging, budget)

    cost = quote(days)
    plan["trip_cost"] = cost
    plan["cost_inputs"] = dict(guests=guests, nights=days - 1, rooms=rooms if days > 1 else 0,
                               origin=known[0] if known else None, room_base_toman=rate)
    if cost["budget_status"] == "over_estimate":
        for length in range(days - 1, 0, -1):
            shorter = quote(length)
            if shorter["budget_status"] == "within_estimate":
                plan["shorter_option"] = dict(days=length, total_toman=shorter["total_toman"])
                break


def cost_text(plan):
    if "cost_question" in plan:
        return plan["cost_question"]
    if "trip_cost" not in plan:
        return ""
    cost, inputs = plan["trip_cost"], plan["cost_inputs"]
    lines = [f"Group estimate | Travelers: {inputs['guests']} | Nights: {inputs['nights']} "
             f"| Rooms: {inputs['rooms']}"]
    if cost["budget_toman"] is not None:
        lines.append(f"Group budget: {cost['budget_toman']:,} toman")
    lines.append(format_breakdown(cost))
    if cost["total_toman"] is None and plan.get("origin_withheld"):
        lines.append("Departure city withheld. Intercity travel is excluded.")
    elif cost["total_toman"] is None:
        lines.append("Which supported city are you leaving from?" if not inputs["origin"]
                     else "Destination coordinates are unavailable.")
    else:
        lines.append("Intercity travel uses a distance allowance, not a fare.")
    if "shorter_option" in plan:
        alt = plan["shorter_option"]
        unit = "day" if alt["days"] == 1 else "days"
        lines.append(f"Shorter option: {alt['days']} {unit} for an estimated "
                     f"{alt['total_toman']:,} toman. Would you like to revise the plan?")
    elif cost["budget_status"] == "over_estimate":
        lines.append("No shorter duration fits this estimate with the same assumptions.")
    return "\n".join(lines)
