CREATE TABLE IF NOT EXISTS game_media (
    media_id INTEGER PRIMARY KEY,
    game_id INTEGER NOT NULL,
    original_name TEXT NOT NULL CHECK(length(original_name) BETWEEN 1 AND 255),
    stored_name TEXT NOT NULL CHECK(length(stored_name) BETWEEN 1 AND 100),
    media_type TEXT NOT NULL CHECK(media_type IN ('image', 'video')),
    mime_type TEXT NOT NULL CHECK(mime_type IN (
        'image/jpeg', 'image/png', 'image/gif', 'image/webp',
        'video/mp4', 'video/webm', 'video/quicktime', 'video/x-m4v'
    )),
    size_bytes INTEGER NOT NULL CHECK(size_bytes BETWEEN 1 AND 104857600),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (game_id) REFERENCES games(game_id) ON DELETE CASCADE,
    UNIQUE(game_id, stored_name)
);

CREATE INDEX IF NOT EXISTS idx_game_media_game ON game_media(game_id);
