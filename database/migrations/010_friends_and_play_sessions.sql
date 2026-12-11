CREATE TABLE IF NOT EXISTS friends (
    friend_id INTEGER PRIMARY KEY,
    display_name TEXT NOT NULL UNIQUE COLLATE NOCASE
        CHECK(length(trim(display_name)) BETWEEN 1 AND 40),
    achievement_count INTEGER NOT NULL DEFAULT 0 CHECK(achievement_count >= 0),
    playtime_minutes INTEGER NOT NULL DEFAULT 0 CHECK(playtime_minutes >= 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS play_sessions (
    session_id INTEGER PRIMARY KEY,
    game_id INTEGER NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK(duration_minutes BETWEEN 1 AND 1440),
    played_at TEXT NOT NULL,
    FOREIGN KEY (game_id) REFERENCES games(game_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_play_sessions_played_at
    ON play_sessions(played_at);
CREATE INDEX IF NOT EXISTS idx_play_sessions_game
    ON play_sessions(game_id);
