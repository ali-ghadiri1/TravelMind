CREATE TABLE IF NOT EXISTS cities (
    slug TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL,
    latitude REAL, longitude REAL
);
CREATE TABLE IF NOT EXISTS hotels (
    id INTEGER PRIMARY KEY,
    city TEXT NOT NULL REFERENCES cities(slug),
    name TEXT NOT NULL, UNIQUE(city,name)
);
CREATE TABLE IF NOT EXISTS observations (
    hotel_id INTEGER NOT NULL REFERENCES hotels(id),
    room TEXT NOT NULL, capacity INTEGER NOT NULL CHECK(capacity>0),
    toman INTEGER NOT NULL CHECK(toman>0),
    observed TEXT NOT NULL, arrival TEXT NOT NULL, departure TEXT NOT NULL,
    url TEXT NOT NULL, status TEXT NOT NULL,
    PRIMARY KEY(hotel_id,room,arrival,departure,observed,url)
);
CREATE INDEX IF NOT EXISTS by_date ON observations(arrival,capacity,toman);
CREATE TABLE IF NOT EXISTS places (
    city TEXT NOT NULL REFERENCES cities(slug), name TEXT NOT NULL,
    category TEXT NOT NULL, PRIMARY KEY(city,name)
);
CREATE TABLE IF NOT EXISTS distances (
    hotel_id INTEGER NOT NULL REFERENCES hotels(id),
    city TEXT NOT NULL, place TEXT NOT NULL, metres INTEGER CHECK(metres>=0),
    FOREIGN KEY(city,place) REFERENCES places(city,name),
    PRIMARY KEY(hotel_id,city,place)
);
CREATE VIEW IF NOT EXISTS rates AS
SELECT c.name AS city, h.name AS property, o.* FROM observations o
JOIN hotels h ON o.hotel_id=h.id JOIN cities c ON c.slug=h.city;

CREATE TABLE IF NOT EXISTS weather_cache (
    city TEXT NOT NULL, travel_date TEXT NOT NULL,
    payload TEXT NOT NULL, fetched_at TEXT NOT NULL,
    PRIMARY KEY(city, travel_date)
);
CREATE TABLE IF NOT EXISTS destination_profiles (
 city TEXT PRIMARY KEY REFERENCES cities(slug), interests TEXT NOT NULL,
 cool_months TEXT NOT NULL, nature_score INTEGER NOT NULL, quiet_score INTEGER NOT NULL,
 room_base_toman INTEGER NOT NULL CHECK(room_base_toman>0)
);
CREATE TABLE IF NOT EXISTS simulated_rooms (
 city TEXT REFERENCES cities(slug), property TEXT, room TEXT, capacity INTEGER,
 breakfast INTEGER, base_toman INTEGER, PRIMARY KEY(city,property,room)
);


-- Supplementary attraction metadata for itinerary planning.
-- Nullable fields intentionally remain NULL until independently verified.
CREATE TABLE IF NOT EXISTS place_details (
    city TEXT NOT NULL,
    name TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    visit_duration_min INTEGER CHECK(visit_duration_min IS NULL OR visit_duration_min > 0),
    opening_hours TEXT,
    estimated_fee_toman INTEGER CHECK(estimated_fee_toman IS NULL OR estimated_fee_toman >= 0),
    best_months TEXT,
    difficulty TEXT CHECK(difficulty IS NULL OR difficulty IN ('easy','moderate','hard','unknown')),
    source_url TEXT,
    verification_status TEXT NOT NULL DEFAULT 'pending'
        CHECK(verification_status IN ('pending','verified','needs_review','rejected')),
    source_note TEXT,
    PRIMARY KEY(city, name),
    FOREIGN KEY(city, name) REFERENCES places(city, name) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS place_details_by_city_status
    ON place_details(city, verification_status);
