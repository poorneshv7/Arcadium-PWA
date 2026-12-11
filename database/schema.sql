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

CREATE TABLE IF NOT EXISTS item_categories (
    category_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE
);

INSERT OR IGNORE INTO item_categories (category_id, name) VALUES
(1, 'Resource'), (2, 'Material'), (3, 'Tool'), (4, 'Equipment'),
(5, 'Consumable'), (6, 'Collectible'), (7, 'Cosmetic'), (8, 'Quest Item'), (9, 'Other');

CREATE TABLE IF NOT EXISTS items (
    item_id INTEGER PRIMARY KEY,
    game_id INTEGER NOT NULL,
    name TEXT NOT NULL COLLATE NOCASE,
    category_id INTEGER NOT NULL,
    rarity TEXT NOT NULL DEFAULT 'Unclassified'
        CHECK(rarity IN ('Common', 'Uncommon', 'Rare', 'Epic', 'Legendary', 'Unique', 'Unclassified')),
    description TEXT CHECK(description IS NULL OR length(description) <= 2000),
    acquisition_notes TEXT CHECK(acquisition_notes IS NULL OR length(acquisition_notes) <= 2000),
    quantity_owned INTEGER NOT NULL DEFAULT 0 CHECK(quantity_owned >= 0),
    target_quantity INTEGER NOT NULL DEFAULT 1 CHECK(target_quantity > 0),
    image_path TEXT NOT NULL DEFAULT '/static/images/items/placeholder.svg',
    is_favourite INTEGER NOT NULL DEFAULT 0 CHECK(is_favourite IN (0, 1)),
    notes TEXT CHECK(notes IS NULL OR length(notes) <= 3000),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (game_id) REFERENCES games(game_id) ON DELETE RESTRICT,
    FOREIGN KEY (category_id) REFERENCES item_categories(category_id),
    UNIQUE(game_id, name)
);

CREATE INDEX IF NOT EXISTS idx_items_game ON items(game_id);
CREATE INDEX IF NOT EXISTS idx_items_category ON items(category_id);
CREATE INDEX IF NOT EXISTS idx_items_rarity ON items(rarity);
CREATE INDEX IF NOT EXISTS idx_items_favourite ON items(is_favourite);
CREATE INDEX IF NOT EXISTS idx_items_name ON items(name);

CREATE TABLE IF NOT EXISTS item_attributes (
    attribute_id INTEGER PRIMARY KEY,
    item_id INTEGER NOT NULL,
    attribute_name TEXT NOT NULL CHECK(length(trim(attribute_name)) BETWEEN 1 AND 100),
    attribute_value TEXT NOT NULL CHECK(length(trim(attribute_value)) BETWEEN 1 AND 300),
    unit TEXT CHECK(unit IS NULL OR length(unit) <= 50),
    FOREIGN KEY (item_id) REFERENCES items(item_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_item_attributes_item ON item_attributes(item_id);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

INSERT OR IGNORE INTO app_settings (key, value) VALUES
('display_name', 'Player'),
('library_view', 'grid'),
('compact_cards', '1'),
('reduce_motion', '0'),
('show_recent_activity', '1');