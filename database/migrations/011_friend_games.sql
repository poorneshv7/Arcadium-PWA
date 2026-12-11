CREATE TABLE IF NOT EXISTS friend_games (
    friend_game_id INTEGER PRIMARY KEY,
    friend_id INTEGER NOT NULL,
    game_title TEXT NOT NULL CHECK(length(trim(game_title)) BETWEEN 1 AND 150),
    FOREIGN KEY (friend_id) REFERENCES friends(friend_id) ON DELETE CASCADE,
    UNIQUE(friend_id, game_title)
);

CREATE INDEX IF NOT EXISTS idx_friend_games_friend
    ON friend_games(friend_id);
