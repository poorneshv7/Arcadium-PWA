PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS genres (
    genre_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE
);

CREATE TABLE IF NOT EXISTS platforms (
    platform_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE
);

CREATE TABLE IF NOT EXISTS games (
    game_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL COLLATE NOCASE CHECK(length(trim(title)) BETWEEN 1 AND 150),
    genre_id INTEGER NOT NULL,
    platform_id INTEGER NOT NULL,
    developer TEXT CHECK(developer IS NULL OR length(developer) <= 150),
    publisher TEXT CHECK(publisher IS NULL OR length(publisher) <= 150),
    release_year INTEGER CHECK(release_year IS NULL OR release_year BETWEEN 1950 AND 2031),
    description TEXT CHECK(description IS NULL OR length(description) <= 2000),
    status TEXT NOT NULL DEFAULT 'Backlog'
        CHECK(status IN ('Backlog', 'Playing', 'Completed', 'Abandoned', 'Wishlist')),
    rating INTEGER CHECK(rating IS NULL OR rating BETWEEN 1 AND 10),
    playtime_minutes INTEGER NOT NULL DEFAULT 0 CHECK(playtime_minutes >= 0),
    review TEXT CHECK(review IS NULL OR length(review) <= 3000),
    cover_image TEXT NOT NULL DEFAULT '/static/images/placeholder.svg',
    is_favourite INTEGER NOT NULL DEFAULT 0 CHECK(is_favourite IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (genre_id) REFERENCES genres(genre_id),
    FOREIGN KEY (platform_id) REFERENCES platforms(platform_id),
    UNIQUE(title, platform_id)
);

CREATE INDEX IF NOT EXISTS idx_games_title ON games(title);
CREATE INDEX IF NOT EXISTS idx_games_genre ON games(genre_id);
CREATE INDEX IF NOT EXISTS idx_games_platform ON games(platform_id);
CREATE INDEX IF NOT EXISTS idx_games_status ON games(status);
CREATE INDEX IF NOT EXISTS idx_games_favourite ON games(is_favourite);