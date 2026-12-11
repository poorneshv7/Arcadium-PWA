CREATE TABLE IF NOT EXISTS game_steam_data (
    game_id INTEGER PRIMARY KEY,
    app_id INTEGER NOT NULL UNIQUE,
    store_url TEXT NOT NULL,
    demo_app_id INTEGER,
    review_total INTEGER,
    review_positive INTEGER,
    review_negative INTEGER,
    review_score REAL,
    store_synced_at TEXT,
    review_synced_at TEXT,
    FOREIGN KEY (game_id) REFERENCES games(game_id) ON DELETE CASCADE
);

INSERT OR IGNORE INTO app_settings (key, value) VALUES ('steam_id', '');
