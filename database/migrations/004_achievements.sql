CREATE TABLE IF NOT EXISTS achievements (
    achievement_id INTEGER PRIMARY KEY,
    game_id INTEGER NOT NULL,
    title TEXT NOT NULL CHECK(length(trim(title)) BETWEEN 1 AND 120),
    description TEXT CHECK(description IS NULL OR length(description) <= 300),
    is_demo INTEGER NOT NULL DEFAULT 0 CHECK(is_demo IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (game_id) REFERENCES games(game_id) ON DELETE CASCADE,
    UNIQUE(game_id, title)
);

CREATE INDEX IF NOT EXISTS idx_achievements_game ON achievements(game_id);

CREATE TABLE IF NOT EXISTS achievement_unlocks (
    achievement_id INTEGER PRIMARY KEY,
    unlocked_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (achievement_id) REFERENCES achievements(achievement_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_achievement_unlocks_date ON achievement_unlocks(unlocked_at);
