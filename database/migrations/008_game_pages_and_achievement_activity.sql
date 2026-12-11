CREATE TABLE IF NOT EXISTS game_external_links (
    game_id INTEGER PRIMARY KEY,
    external_url TEXT NOT NULL,
    link_label TEXT NOT NULL,
    FOREIGN KEY (game_id) REFERENCES games(game_id) ON DELETE CASCADE
);

INSERT OR IGNORE INTO app_settings (key, value)
VALUES ('achievement_samples_seeded', '0');
