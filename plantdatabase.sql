-- LeafLog schema (matches the Milestone 2 Crow's Foot diagram)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS Location (
  location_id INTEGER PRIMARY KEY AUTOINCREMENT,
  name        TEXT NOT NULL UNIQUE,
  room        TEXT,
  light_level TEXT CHECK (light_level IN ('low', 'medium', 'high'))
);

CREATE TABLE IF NOT EXISTS Species (
  species_id          INTEGER PRIMARY KEY AUTOINCREMENT,
  common_name         TEXT NOT NULL UNIQUE,
  scientific_name     TEXT,
  water_interval_days INTEGER NOT NULL CHECK (water_interval_days > 0),
  light_needs         TEXT CHECK (light_needs IN ('low', 'medium', 'high'))
);

CREATE TABLE IF NOT EXISTS Plant (
  plant_id                  INTEGER PRIMARY KEY AUTOINCREMENT,
  species_id                INTEGER NOT NULL REFERENCES Species(species_id),
  location_id               INTEGER NOT NULL REFERENCES Location(location_id),
  nickname                  TEXT NOT NULL,
  acquired_date             DATE,
  age_months_at_acquisition INTEGER CHECK (age_months_at_acquisition >= 0)
);

CREATE TABLE IF NOT EXISTS Watering (
  watering_id INTEGER PRIMARY KEY AUTOINCREMENT,
  plant_id    INTEGER NOT NULL REFERENCES Plant(plant_id) ON DELETE CASCADE,
  watered_at  DATETIME NOT NULL,
  amount_ml   INTEGER CHECK (amount_ml >= 0),
  notes       TEXT
);

CREATE TABLE IF NOT EXISTS Scheduled_Watering (
  schedule_id           INTEGER PRIMARY KEY AUTOINCREMENT,
  plant_id              INTEGER NOT NULL REFERENCES Plant(plant_id) ON DELETE CASCADE,
  fulfilled_watering_id INTEGER UNIQUE REFERENCES Watering(watering_id) ON DELETE SET NULL,
  scheduled_date        DATE NOT NULL,
  status                TEXT NOT NULL DEFAULT 'PENDING'
                        CHECK (status IN ('PENDING', 'DONE', 'SKIPPED'))
);

CREATE TABLE IF NOT EXISTS Plant_Note (
  note_id   INTEGER PRIMARY KEY AUTOINCREMENT,
  plant_id  INTEGER NOT NULL REFERENCES Plant(plant_id) ON DELETE CASCADE,
  note_date DATE NOT NULL,
  note_text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS Tag (
  tag_id   INTEGER PRIMARY KEY AUTOINCREMENT,
  tag_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS Plant_Tag (
  plant_id INTEGER NOT NULL REFERENCES Plant(plant_id) ON DELETE CASCADE,
  tag_id   INTEGER NOT NULL REFERENCES Tag(tag_id) ON DELETE CASCADE,
  PRIMARY KEY (plant_id, tag_id)
);
