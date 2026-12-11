INSERT OR IGNORE INTO genres (genre_id, name) VALUES
(1, 'Adventure'), (2, 'Action'), (3, 'Puzzle'), (4, 'Simulation'),
(5, 'Racing'), (6, 'RPG'), (7, 'Sports'), (8, 'Sandbox'),
(9, 'Strategy');

INSERT OR IGNORE INTO platforms (platform_id, name) VALUES
(1, 'PC'), (2, 'PlayStation 5'), (3, 'Xbox Series X|S'), (4, 'Nintendo Switch');

INSERT OR IGNORE INTO games
(game_id, title, genre_id, platform_id, developer, publisher, release_year, description,
 status, rating, playtime_minutes, review, cover_image, is_favourite)
VALUES
(1, 'Minecraft', 8, 1, 'Mojang Studios', 'Xbox Game Studios', 2011, 'A sandbox for building, exploring and surviving.', 'Playing', 9, 1840, 'Excellent for creative and shared sessions.', '/static/images/games/miencraft.jpg', 1),
(2, 'Terraria', 8, 1, 'Re-Logic', 'Re-Logic', 2011, 'A two-dimensional exploration and crafting adventure.', 'Playing', 8, 2600, 'Packed with discoveries and progression.', '/static/images/games/terraria.jpg', 1),
(6, 'Forza Horizon 5', 5, 3, 'Playground Games', 'Xbox Game Studios', 2021, 'A large open-road racing festival set across varied environments.', 'Playing', 8, 730, 'Great for short races and events.', '/static/images/games/forza.jpg', 0),
(12, 'Trackmania', 5, 1, 'Ubisoft Nadeo', 'Ubisoft', 2020, 'Fast arcade racing with community tracks and time trials.', 'Playing', 8, 140, NULL, '/static/images/games/trackmania.jpg', 0),
(13, 'Euro Truck Simulator 2', 7, 1, 'SCS Software', 'SCS Software', 2012, 'A measured driving and transport simulation.', 'Backlog', NULL, 0, NULL, '/static/images/games/eurotruck.jpg', 0),
(17, 'Cyberpunk 2077', 6, 1, 'CD Projekt Red', 'CD Projekt', 2020, 'An open-world role-playing adventure set in Night City.', 'Backlog', NULL, 0, NULL, '/static/images/games/cyberpunk2077.jpg', 0),
(18, 'Stray', 1, 1, 'BlueTwelve Studio', 'Annapurna Interactive', 2022, 'A curious cat explores a mysterious cybercity.', 'Playing', NULL, 0, NULL, '/static/images/games/stray.jpg', 0),
(19, 'VALORANT', 2, 1, 'Riot Games', 'Riot Games', 2020, 'A team-based tactical first-person shooter.', 'Playing', NULL, 0, NULL, '/static/images/games/valorant.jpg', 0),
(20, 'Apex Legends', 2, 1, 'Respawn Entertainment', 'Electronic Arts', 2019, 'A squad-focused battle royale with distinctive legends.', 'Backlog', NULL, 0, NULL, '/static/images/games/apex.jpg', 0),
(21, 'Overwatch', 2, 1, 'Blizzard Entertainment', 'Blizzard Entertainment', 2016, 'A team-based hero action game.', 'Backlog', NULL, 0, NULL, '/static/images/games/overwatch.jpg', 0),
(22, 'Marvel Rivals', 2, 1, 'NetEase Games', 'NetEase Games', 2024, 'A team-based superhero action game.', 'Playing', NULL, 0, NULL, '/static/images/games/marvel rivals.jpg', 0),
(23, 'Call of Duty: Modern Warfare', 2, 1, 'Infinity Ward', 'Activision', 2019, 'A contemporary military first-person shooter campaign.', 'Backlog', NULL, 0, NULL, '/static/images/games/cod mw4.jpg', 0),
(24, 'Warframe', 2, 1, 'Digital Extremes', 'Digital Extremes', 2013, 'A cooperative science-fiction action role-playing game.', 'Playing', NULL, 0, NULL, '/static/images/games/warframe.jpg', 0),
(25, 'Elden Ring', 6, 1, 'FromSoftware', 'Bandai Namco Entertainment', 2022, 'An expansive dark-fantasy action role-playing adventure.', 'Backlog', NULL, 0, NULL, '/static/images/games/eldenring.jpg', 0),
(26, 'Red Dead Redemption 2', 1, 1, 'Rockstar Studios', 'Rockstar Games', 2018, 'An open-world action adventure set across a changing frontier.', 'Backlog', NULL, 0, NULL, '/static/images/games/rdr2.jpg', 0),
(27, 'Grand Theft Auto VI', 2, 1, 'Rockstar Studios', 'Rockstar Games', NULL, 'An upcoming open-world action-adventure catalogue entry.', 'Wishlist', NULL, 0, NULL, '/static/images/games/gta6.webp', 0),
(28, 'Grand Theft Auto V', 2, 1, 'Rockstar North', 'Rockstar Games', 2013, 'An open-world action-adventure game centred on a criminal ensemble.', 'Backlog', NULL, 0, NULL, '/static/images/games/gta5.png', 0),
(29, 'Counter-Strike 2', 2, 1, 'Valve', 'Valve', 2023, 'A competitive team-based first-person shooter.', 'Playing', NULL, 0, NULL, '/static/images/games/cs2.jpg', 0),
(30, 'Dota 2', 9, 1, 'Valve', 'Valve', 2013, 'A competitive multiplayer online battle arena game.', 'Backlog', NULL, 0, NULL, '/static/images/games/dota2.jpg', 0),
(31, 'Rainbow Six Extraction', 2, 1, 'Ubisoft Montreal', 'Ubisoft', 2022, 'A cooperative tactical action game against an alien threat.', 'Backlog', NULL, 0, NULL, '/static/images/games/rainbow6.jpg', 0);
