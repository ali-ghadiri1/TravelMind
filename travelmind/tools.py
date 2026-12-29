from datetime import date

def options(db, guests, budget, arrival, breakfast=False, city="شیراز"):
    """One room per party. Return the cheapest eligible record per property."""
    if guests < 1 or budget < 0:
        raise ValueError("Invalid guests or budget")
    date.fromisoformat(arrival)
    return db.execute("""
        WITH ranked AS (
            SELECT *, row_number() OVER (
                PARTITION BY property ORDER BY toman, capacity, room
            ) AS position FROM rates
            WHERE city=? AND arrival=? AND capacity>=? AND toman<=?
              AND (status='breakfast' OR (status='room_only' AND ?=0))
        )
        SELECT property,room,toman,url FROM ranked WHERE position=1 ORDER BY toman,property
    """, (city, arrival, guests, budget, breakfast)).fetchall()



def attractions(db, city, category=None):
    """Return curated place names for one city, optionally filtered by interest."""
    return db.execute("""SELECT p.name, p.category FROM places p
        JOIN cities c ON p.city=c.slug WHERE c.name=? AND (? IS NULL OR p.category=?)
        ORDER BY p.name""", (city, category, category)).fetchall()
