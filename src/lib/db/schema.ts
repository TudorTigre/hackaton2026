// Database tables (PLAN.md section 3). SQLite for the proof of concept.
// The same tables can move to Postgres (Supabase) later.

export const SCHEMA = `
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
  id            INTEGER PRIMARY KEY,
  email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL CHECK (role IN ('athlete','coach','admin')),
  full_name     TEXT NOT NULL,
  created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
  token      TEXT PRIMARY KEY,
  user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS coaches (
  user_id            INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  bio                TEXT NOT NULL DEFAULT '',
  city               TEXT NOT NULL DEFAULT '',
  area               TEXT NOT NULL DEFAULT '',
  venue              TEXT NOT NULL DEFAULT '',
  level              TEXT NOT NULL DEFAULT '',
  travel_km          INTEGER NOT NULL DEFAULT 0,
  price_eur          INTEGER NOT NULL DEFAULT 0,
  session_minutes    INTEGER NOT NULL DEFAULT 60,
  cancellation_terms TEXT NOT NULL DEFAULT '',
  approval_status    TEXT NOT NULL DEFAULT 'pending'
                     CHECK (approval_status IN ('pending','approved','rejected')),
  approved_at        TEXT,
  rejection_reason   TEXT,
  trial_used         INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS coach_sports (
  coach_id   INTEGER NOT NULL REFERENCES coaches(user_id) ON DELETE CASCADE,
  sport_slug TEXT NOT NULL,
  PRIMARY KEY (coach_id, sport_slug)
);

CREATE TABLE IF NOT EXISTS subscriptions (
  id                 INTEGER PRIMARY KEY,
  coach_id           INTEGER NOT NULL REFERENCES coaches(user_id) ON DELETE CASCADE,
  plan               TEXT NOT NULL CHECK (plan IN ('trial','monthly','yearly')),
  status             TEXT NOT NULL CHECK (status IN ('trialing','active','cancelled')),
  started_at         TEXT NOT NULL,
  current_period_end TEXT NOT NULL,
  cancelled_at       TEXT
);

CREATE TABLE IF NOT EXISTS availability (
  id         INTEGER PRIMARY KEY,
  coach_id   INTEGER NOT NULL REFERENCES coaches(user_id) ON DELETE CASCADE,
  weekday    INTEGER NOT NULL CHECK (weekday BETWEEN 1 AND 7),
  start_time TEXT NOT NULL,
  end_time   TEXT NOT NULL,
  CHECK (start_time < end_time)
);

CREATE TABLE IF NOT EXISTS bookings (
  id           INTEGER PRIMARY KEY,
  athlete_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  coach_id     INTEGER NOT NULL REFERENCES coaches(user_id) ON DELETE CASCADE,
  sport_slug   TEXT NOT NULL,
  starts_at    TEXT NOT NULL,
  ends_at      TEXT NOT NULL,
  note         TEXT NOT NULL DEFAULT '',
  status       TEXT NOT NULL
               CHECK (status IN ('requested','confirmed','declined','cancelled','completed')),
  price_eur    INTEGER NOT NULL,
  created_at   TEXT NOT NULL,
  decided_at   TEXT,
  completed_at TEXT,
  cancelled_by TEXT
);

-- A coach cannot have two open bookings that start at the same time.
CREATE UNIQUE INDEX IF NOT EXISTS bookings_no_double
  ON bookings (coach_id, starts_at) WHERE status IN ('requested','confirmed');

CREATE TABLE IF NOT EXISTS messages (
  id         INTEGER PRIMARY KEY,
  booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
  sender_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  body       TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reviews (
  id         INTEGER PRIMARY KEY,
  booking_id INTEGER NOT NULL UNIQUE REFERENCES bookings(id) ON DELETE CASCADE,
  athlete_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  coach_id   INTEGER NOT NULL REFERENCES coaches(user_id) ON DELETE CASCADE,
  rating     INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
  comment    TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL
);
`;
