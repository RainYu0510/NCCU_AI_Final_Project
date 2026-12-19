-- Phase 1 design only. Do not initialize production database from this without review.
PRAGMA foreign_keys = ON;
CREATE TABLE sessions (
    id TEXT PRIMARY KEY NOT NULL,
    created_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL
);
CREATE TABLE rounds (
    id TEXT PRIMARY KEY NOT NULL,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    scenario_id TEXT NOT NULL,
    scenario_version TEXT NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('rent','job','tickets','support')),
    status TEXT NOT NULL CHECK(status IN ('active','completed')),
    created_at TEXT NOT NULL,
    completed_at TEXT,
    CHECK((status='active' AND completed_at IS NULL) OR (status='completed' AND completed_at IS NOT NULL))
);
CREATE UNIQUE INDEX one_active_round ON rounds(session_id) WHERE status='active';
CREATE INDEX rounds_session ON rounds(session_id, status);
CREATE TABLE attempts (
    round_id TEXT PRIMARY KEY NOT NULL REFERENCES rounds(id) ON DELETE CASCADE,
    action_id TEXT NOT NULL,
    signal_ids_json TEXT NOT NULL,
    action_correct INTEGER NOT NULL CHECK(action_correct IN (0,1)),
    correct_signal_ids_json TEXT NOT NULL,
    missed_signal_ids_json TEXT NOT NULL,
    extra_signal_ids_json TEXT NOT NULL,
    score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 100),
    feedback_mode TEXT NOT NULL CHECK(feedback_mode IN ('ai','fallback')),
    feedback_text TEXT NOT NULL,
    created_at TEXT NOT NULL
);
