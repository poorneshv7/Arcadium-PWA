BEGIN IMMEDIATE;

ALTER TABLE games ADD COLUMN ownership_status TEXT NOT NULL DEFAULT 'unknown'
    CHECK(ownership_status IN ('owned', 'not-owned', 'unknown'));
ALTER TABLE games ADD COLUMN installation_status TEXT NOT NULL DEFAULT 'unknown'
    CHECK(installation_status IN ('installed', 'not-installed', 'unknown'));
ALTER TABLE games ADD COLUMN is_wishlisted INTEGER NOT NULL DEFAULT 0
    CHECK(is_wishlisted IN (0, 1));

UPDATE games
SET is_wishlisted = 1, status = 'Backlog'
WHERE status = 'Wishlist';

CREATE INDEX IF NOT EXISTS idx_games_ownership
    ON games(ownership_status);
CREATE INDEX IF NOT EXISTS idx_games_installation
    ON games(installation_status);
CREATE INDEX IF NOT EXISTS idx_games_wishlisted
    ON games(is_wishlisted);

COMMIT;
