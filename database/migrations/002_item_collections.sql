PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS item_categories (
    category_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE
);

INSERT OR IGNORE INTO item_categories (category_id, name) VALUES
(1, 'Resource'),
(2, 'Material'),
(3, 'Tool'),
(4, 'Equipment'),
(5, 'Consumable'),
(6, 'Collectible'),
(7, 'Cosmetic'),
(8, 'Quest Item'),
(9, 'Other');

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
    item_id INTEGER NOT NOT NULL,
    attribute_name TEXT NOT NULL CHECK(length(trim(attribute_name)) BETWEEN 1 AND 100),
    attribute_value TEXT NOT NULL CHECK(length(trim(attribute_value)) BETWEEN 1 AND 300),
    unit TEXT CHECK(unit IS NULL OR length(unit) <= 50),
    FOREIGN KEY (item_id) REFERENCES items(item_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_item_attributes_item ON item_attributes(item_id);
