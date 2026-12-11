import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timedelta, timezone


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "instance" / "arcadium.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"
SEED_PATH = BASE_DIR / "database" / "seed.sql"
ITEM_MIGRATION_PATH = BASE_DIR / "database" / "migrations" / "002_item_collections.sql"
ITEM_SEED_PATH = BASE_DIR / "database" / "seed_items.sql"
SETTINGS_MIGRATION_PATH = BASE_DIR / "database" / "migrations" / "003_app_settings.sql"
ACHIEVEMENTS_MIGRATION_PATH = BASE_DIR / "database" / "migrations" / "004_achievements.sql"
GAME_MEDIA_MIGRATION_PATH = BASE_DIR / "database" / "migrations" / "005_game_media.sql"
REMOVE_SAMPLE_ACHIEVEMENTS_MIGRATION_PATH = BASE_DIR / "database" / "migrations" / "006_remove_sample_achievements.sql"
STEAM_INTEGRATION_MIGRATION_PATH = BASE_DIR / "database" / "migrations" / "007_steam_integration.sql"
GAME_PAGES_MIGRATION_PATH = BASE_DIR / "database" / "migrations" / "008_game_pages_and_achievement_activity.sql"
REALISTIC_ACHIEVEMENT_NAMES_MIGRATION_PATH = BASE_DIR / "database" / "migrations" / "009_realistic_achievement_names.sql"
FRIENDS_AND_PLAY_SESSIONS_MIGRATION_PATH = BASE_DIR / "database" / "migrations" / "010_friends_and_play_sessions.sql"
FRIEND_GAMES_MIGRATION_PATH = BASE_DIR / "database" / "migrations" / "011_friend_games.sql"

STEAM_GAME_LINKS = (
    (2, "Terraria", 105600),
    (6, "Forza Horizon 5", 1551360),
    (12, "Trackmania", 2225070),
    (13, "Euro Truck Simulator 2", 227300),
    (17, "Cyberpunk 2077", 1091500),
    (18, "Stray", 1332010),
    (20, "Apex Legends", 1172470),
    (21, "Overwatch", 2357570),
    (22, "Marvel Rivals", 2767030),
    (24, "Warframe", 230410),
    (25, "Elden Ring", 1245620),
    (26, "Red Dead Redemption 2", 1174180),
    (28, "Grand Theft Auto V", 271590),
    (29, "Counter-Strike 2", 730),
    (30, "Dota 2", 570),
    (31, "Rainbow Six Extraction", 2379390),
)

OFFICIAL_GAME_LINKS = (
    (
        1,
        "Minecraft",
        "https://www.minecraft.net/en-us/store/minecraft-java-bedrock-edition-pc",
        "Visit official game website",
    ),
    (
        2,
        "Terraria",
        "https://terraria.org/",
        "Visit official game website",
    ),
    (
        6,
        "Forza Horizon 5",
        "https://forza.net/horizon",
        "Visit official game website",
    ),
    (
        12,
        "Trackmania",
        "https://www.trackmania.com/",
        "Visit official game website",
    ),
    (
        13,
        "Euro Truck Simulator 2",
        "https://eurotrucksimulator2.com/",
        "Visit official game website",
    ),
    (
        17,
        "Cyberpunk 2077",
        "https://www.cyberpunk.net/en/",
        "Visit official game website",
    ),
    (
        18,
        "Stray",
        "https://annapurnainteractive.com/games/stray",
        "Visit official game website",
    ),
    (
        19,
        "VALORANT",
        "https://playvalorant.com/en-us/",
        "Visit official game website",
    ),
    (
        20,
        "Apex Legends",
        "https://www.ea.com/games/apex-legends",
        "Visit official game website",
    ),
    (
        21,
        "Overwatch",
        "https://overwatch.blizzard.com/en-us/",
        "Visit official game website",
    ),
    (
        22,
        "Marvel Rivals",
        "https://www.marvelrivals.com/",
        "Visit official game website",
    ),
    (
        23,
        "Call of Duty: Modern Warfare",
        "https://www.callofduty.com/modernwarfare",
        "Visit official game website",
    ),
    (
        24,
        "Warframe",
        "https://www.warframe.com/",
        "Visit official game website",
    ),
    (
        25,
        "Elden Ring",
        "https://en.bandainamcoent.eu/elden-ring/elden-ring",
        "Visit official game website",
    ),
    (
        26,
        "Red Dead Redemption 2",
        "https://www.rockstargames.com/reddeadredemption2",
        "Visit official game website",
    ),
    (
        27,
        "Grand Theft Auto VI",
        "https://www.rockstargames.com/VI",
        "Visit official game website",
    ),
    (
        28,
        "Grand Theft Auto V",
        "https://www.rockstargames.com/gta-v",
        "Visit official game website",
    ),
    (
        29,
        "Counter-Strike 2",
        "https://www.counter-strike.net/cs2",
        "Visit official game website",
    ),
    (
        30,
        "Dota 2",
        "https://www.dota2.com/home",
        "Visit official game website",
    ),
    (
        31,
        "Rainbow Six Extraction",
        "https://www.ubisoft.com/en-us/games/tom-clancys-rainbow-six-extraction",
        "Visit official game website",
    ),
)

ARCADIUM_ACHIEVEMENT_RULES = (
    {
        "key": "first-milestone",
        "title": "First milestone",
        "description": "Complete an initial game objective",
        "icon": "flag",
        "unlocked_when": "first",
    },
    {
        "key": "explorer",
        "title": "Explorer",
        "description": "Log at least two hours of playtime",
        "icon": "compass",
        "unlocked_when": "explorer",
    },
    {
        "key": "collector",
        "title": "Collector",
        "description": "Complete a personal collection",
        "icon": "gem",
        "unlocked_when": "collector",
    },
    {
        "key": "completionist",
        "title": "Completionist",
        "description": "Complete all tracked objectives",
        "icon": "trophy",
        "unlocked_when": "completionist",
    },
    {
        "key": "master-explorer",
        "title": "Master explorer",
        "description": "Add a screenshot or recording for this game",
        "icon": "star",
        "unlocked_when": "master",
    },
)

SEEDED_ACHIEVEMENT_EXAMPLES = {
    1: (
        ("First Night, Safe", "Build a shelter before nightfall."),
        ("Stone Tools Ready", "Prepare a basic set of stone tools."),
    ),
    2: (
        ("Through the First Night", "Make it through your first night on the surface."),
        ("Below the Surface", "Explore underground and return with useful supplies."),
    ),
    6: (
        ("Festival Arrival", "Complete an opening showcase event."),
        ("Road Trip Ready", "Discover a new route across the festival map."),
    ),
    12: (
        ("Clean Finish", "Complete a track without resetting."),
        ("Split-Second Gain", "Improve a personal best on a familiar track."),
    ),
    13: (
        ("First Delivery", "Complete a delivery and return with the cargo intact."),
        ("Long-Haul Routine", "Finish a longer route without incident."),
    ),
    17: (
        ("Welcome to the City", "Finish an early job in Night City."),
        ("Chrome and Consequence", "Complete a mission after preparing an upgrade."),
    ),
    18: (
        ("Alleys and Rooftops", "Reach a new district by exploring above street level."),
        ("Small Clue, Big Lead", "Find a detail that moves the journey forward."),
    ),
    19: (
        ("First Round Win", "Win a round in a tactical match."),
        ("Utility Timing", "Use an ability to help secure a round."),
    ),
    20: (
        ("Safe Landing", "Reach the ground and survive the opening encounter."),
        ("Squad Follow-Through", "Stay with your squad through a fight."),
    ),
    21: (
        ("Objective in Sight", "Contribute to securing an objective."),
        ("Back in the Fight", "Rejoin the team and help win a fight."),
    ),
    22: (
        ("First Team-Up", "Use a hero ability to support a teammate."),
        ("Rivalry Turnaround", "Help your team regain control of an objective."),
    ),
    23: (
        ("Mission Start", "Complete an early campaign objective."),
        ("Clear the Route", "Secure a path through a contested area."),
    ),
    24: (
        ("Awakening", "Complete an early mission and return to the Orbiter."),
        ("Loadout Ready", "Equip a new weapon or Warframe configuration."),
    ),
    25: (
        ("Grace and Guidance", "Rest at a site of grace beyond the opening area."),
        ("A Worthy Challenge", "Defeat an optional foe after learning its pattern."),
    ),
    26: (
        ("First Camp", "Return to camp after an early ride."),
        ("A Wider Horizon", "Discover a new location while exploring."),
    ),
    27: (
        ("First Move in Leonida", "Complete an early story task in Leonida."),
        ("The City Opens Up", "Explore a new district after an early job."),
    ),
    28: (
        ("First Score", "Complete an early story mission and regroup."),
        ("Across the County", "Visit a new area of Los Santos or Blaine County."),
    ),
    29: (
        ("Opening Round", "Win your first round in a match."),
        ("Economy in Check", "Buy strategically and help secure a round."),
    ),
    30: (
        ("Lane Advantage", "Earn an early lane advantage with your team."),
        ("Fight Together", "Join a team fight and help secure an objective."),
    ),
    31: (
        ("First Extraction", "Complete an objective and leave the mission safely."),
        ("Operator Support", "Support your squad through a difficult encounter."),
    ),
}


@contextmanager
def get_connection(database_path=None):
    path = Path(database_path) if database_path else DATABASE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
    except Exception:
        connection.rollback()
        raise
    else:
        connection.commit()
    finally:
        connection.close()


def initialise_database(database_path=None, seed=False):
    with get_connection(database_path) as connection:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        if ITEM_MIGRATION_PATH.exists():
            connection.executescript(ITEM_MIGRATION_PATH.read_text(encoding="utf-8"))
        if SETTINGS_MIGRATION_PATH.exists():
            connection.executescript(SETTINGS_MIGRATION_PATH.read_text(encoding="utf-8"))
        if ACHIEVEMENTS_MIGRATION_PATH.exists():
            connection.executescript(ACHIEVEMENTS_MIGRATION_PATH.read_text(encoding="utf-8"))
        if GAME_MEDIA_MIGRATION_PATH.exists():
            connection.executescript(GAME_MEDIA_MIGRATION_PATH.read_text(encoding="utf-8"))
        if REMOVE_SAMPLE_ACHIEVEMENTS_MIGRATION_PATH.exists():
            connection.executescript(
                REMOVE_SAMPLE_ACHIEVEMENTS_MIGRATION_PATH.read_text(encoding="utf-8")
            )
        if STEAM_INTEGRATION_MIGRATION_PATH.exists():
            connection.executescript(
                STEAM_INTEGRATION_MIGRATION_PATH.read_text(encoding="utf-8")
            )
        if GAME_PAGES_MIGRATION_PATH.exists():
            connection.executescript(
                GAME_PAGES_MIGRATION_PATH.read_text(encoding="utf-8")
            )
        achievement_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(achievements)")
        }
        if "source" not in achievement_columns:
            connection.execute(
                "ALTER TABLE achievements ADD COLUMN source TEXT NOT NULL DEFAULT 'legacy'"
            )
        if "provider_key" not in achievement_columns:
            connection.execute("ALTER TABLE achievements ADD COLUMN provider_key TEXT")
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_achievements_source "
            "ON achievements(game_id, source)"
        )
        if REALISTIC_ACHIEVEMENT_NAMES_MIGRATION_PATH.exists():
            connection.executescript(
                REALISTIC_ACHIEVEMENT_NAMES_MIGRATION_PATH.read_text(encoding="utf-8")
            )
        if FRIENDS_AND_PLAY_SESSIONS_MIGRATION_PATH.exists():
            connection.executescript(
                FRIENDS_AND_PLAY_SESSIONS_MIGRATION_PATH.read_text(encoding="utf-8")
            )
        if FRIEND_GAMES_MIGRATION_PATH.exists():
            connection.executescript(
                FRIEND_GAMES_MIGRATION_PATH.read_text(encoding="utf-8")
            )
        friend_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(friends)")
        }
        if "is_sample" not in friend_columns:
            connection.execute(
                "ALTER TABLE friends ADD COLUMN is_sample "
                "INTEGER NOT NULL DEFAULT 0 CHECK(is_sample IN (0, 1))"
            )
        for game_id, title, app_id in STEAM_GAME_LINKS:
            connection.execute(
                "INSERT OR IGNORE INTO game_steam_data (game_id, app_id, store_url) "
                "SELECT game_id, ?, ? FROM games WHERE game_id=? AND title=?",
                (
                    app_id,
                    f"https://store.steampowered.com/app/{app_id}/",
                    game_id,
                    title,
                ),
            )
        for game_id, title, external_url, link_label in OFFICIAL_GAME_LINKS:
            connection.execute(
                "INSERT INTO game_external_links "
                "(game_id, external_url, link_label) "
                "SELECT game_id, ?, ? FROM games WHERE game_id=? AND title=? "
                "ON CONFLICT(game_id) DO UPDATE SET "
                "external_url=excluded.external_url, link_label=excluded.link_label",
                (external_url, link_label, game_id, title),
            )
        if seed:
            connection.executescript(SEED_PATH.read_text(encoding="utf-8"))
            for game_id, title, app_id in STEAM_GAME_LINKS:
                connection.execute(
                    "INSERT OR IGNORE INTO game_steam_data (game_id, app_id, store_url) "
                    "SELECT game_id, ?, ? FROM games WHERE game_id=? AND title=?",
                    (
                        app_id,
                        f"https://store.steampowered.com/app/{app_id}/",
                        game_id,
                        title,
                    ),
                )
            for game_id, title, external_url, link_label in OFFICIAL_GAME_LINKS:
                connection.execute(
                    "INSERT INTO game_external_links "
                    "(game_id, external_url, link_label) "
                    "SELECT game_id, ?, ? FROM games WHERE game_id=? AND title=? "
                    "ON CONFLICT(game_id) DO UPDATE SET "
                    "external_url=excluded.external_url, link_label=excluded.link_label",
                    (external_url, link_label, game_id, title),
                )
        _seed_achievement_examples(connection)
        _seed_sample_friends(connection)


def _seed_sample_friends(connection):
    setting = connection.execute(
        "SELECT value FROM app_settings WHERE key='sample_friends_seeded'"
    ).fetchone()
    if setting and setting["value"] == "1":
        return

    friend_count = connection.execute(
        "SELECT COUNT(*) AS count FROM friends"
    ).fetchone()["count"]
    if friend_count == 0:
        profiles = (
            ("Avery", 38, 11240, ("Elden Ring", "Apex Legends", "Terraria", "Stray")),
            ("Jordan", 31, 8460, ("Minecraft", "Forza Horizon 5", "Valorant")),
            ("Morgan", 25, 6720, ("Cyberpunk 2077", "Overwatch", "Trackmania", "Dota 2")),
        )
        for display_name, achievements, playtime, games in profiles:
            cursor = connection.execute(
                "INSERT INTO friends(display_name, achievement_count, "
                "playtime_minutes, is_sample) VALUES (?, ?, ?, 1)",
                (display_name, achievements, playtime),
            )
            connection.executemany(
                "INSERT INTO friend_games(friend_id, game_title) VALUES (?, ?)",
                ((cursor.lastrowid, game) for game in games),
            )
    connection.execute(
        "INSERT INTO app_settings(key, value) VALUES ('sample_friends_seeded', '1') "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value"
    )


def _seed_achievement_examples(connection):
    setting = connection.execute(
        "SELECT value FROM app_settings WHERE key='achievement_samples_seeded'"
    ).fetchone()
    games = connection.execute(
        "SELECT game_id FROM games ORDER BY game_id"
    ).fetchall()
    if not games or (setting and setting["value"] == "1"):
        return

    now = datetime.now(timezone.utc)
    last_index = max(len(games) - 1, 1)
    for index, game in enumerate(games):
        examples = SEEDED_ACHIEVEMENT_EXAMPLES.get(game["game_id"])
        existing = connection.execute(
            "SELECT 1 FROM achievements WHERE game_id=? LIMIT 1",
            (game["game_id"],),
        ).fetchone()
        if existing or not examples:
            continue
        unlocked_title, unlocked_description = examples[0]
        locked_title, locked_description = examples[1]
        connection.execute(
            "INSERT INTO achievements "
            "(game_id, title, description, is_demo, source, provider_key) "
            "VALUES (?, ?, ?, 0, 'seeded', ?)",
            (
                game["game_id"],
                unlocked_title,
                unlocked_description,
                "SEED_FIRST_SESSION",
            ),
        )
        achievement_id = connection.execute(
            "SELECT achievement_id FROM achievements "
            "WHERE game_id=? AND title=?",
            (game["game_id"], unlocked_title),
        ).fetchone()["achievement_id"]
        hours_ago = 2 + round(index * 166 / last_index)
        unlocked_at = (now - timedelta(hours=hours_ago)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        connection.execute(
            "INSERT INTO achievement_unlocks (achievement_id, unlocked_at) "
            "VALUES (?, ?)",
            (achievement_id, unlocked_at),
        )
        connection.execute(
            "INSERT INTO achievements "
            "(game_id, title, description, is_demo, source, provider_key) "
            "VALUES (?, ?, ?, 0, 'seeded', ?)",
            (
                game["game_id"],
                locked_title,
                locked_description,
                "SEED_KEEP_EXPLORING",
            ),
        )
    connection.execute(
        "INSERT INTO app_settings (key, value) "
        "VALUES ('achievement_samples_seeded', '1') "
        "ON CONFLICT(key) DO UPDATE SET value='1'"
    )


def get_genres(database_path=None):
    with get_connection(database_path) as connection:
        return connection.execute(
            "SELECT genre_id, name FROM genres ORDER BY name COLLATE NOCASE"
        ).fetchall()


def get_platforms(database_path=None):
    with get_connection(database_path) as connection:
        return connection.execute(
            "SELECT platform_id, name FROM platforms ORDER BY name COLLATE NOCASE"
        ).fetchall()


def get_app_settings(database_path=None):
    with get_connection(database_path) as connection:
        rows = connection.execute("SELECT key, value FROM app_settings").fetchall()
    settings = {
        "display_name": "Player",
        "library_view": "grid",
        "compact_cards": "1",
        "reduce_motion": "0",
        "theme": "dark",
        "text_size": "default",
        "high_contrast": "0",
        "show_recent_activity": "1",
        "steam_id": "",
    }
    settings.update({row["key"]: row["value"] for row in rows})
    if settings["theme"] not in ("dark", "light", "system"):
        settings["theme"] = "dark"
    if settings["text_size"] not in ("default", "large", "extra-large"):
        settings["text_size"] = "default"
    settings["high_contrast"] = (
        "1" if settings["high_contrast"] == "1" else "0"
    )
    return settings


def save_app_settings(values, database_path=None):
    allowed = {
        "display_name", "library_view", "compact_cards",
        "reduce_motion", "theme", "text_size", "high_contrast",
        "show_recent_activity", "steam_id",
    }
    with get_connection(database_path) as connection:
        for key, value in values.items():
            if key in allowed:
                connection.execute(
                    "INSERT INTO app_settings(key, value) VALUES (?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (key, value),
                )


def create_friend(display_name, achievement_count, playtime_minutes, database_path=None):
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "INSERT INTO friends(display_name, achievement_count, playtime_minutes) "
            "VALUES (?, ?, ?)",
            (display_name, achievement_count, playtime_minutes),
        )
        return cursor.lastrowid


def update_friend(friend_id, display_name, achievement_count, playtime_minutes,
                  database_path=None):
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "UPDATE friends SET display_name=?, achievement_count=?, "
            "playtime_minutes=?, updated_at=strftime('%Y-%m-%dT%H:%M:%SZ', 'now') "
            "WHERE friend_id=?",
            (display_name, achievement_count, playtime_minutes, friend_id),
        )
        return cursor.rowcount > 0


def delete_friend(friend_id, database_path=None):
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "DELETE FROM friends WHERE friend_id=?",
            (friend_id,),
        )
        return cursor.rowcount > 0


def get_friends(database_path=None):
    with get_connection(database_path) as connection:
        return connection.execute(
            "SELECT f.friend_id, f.display_name, f.achievement_count, "
            "f.playtime_minutes, f.is_sample, "
            "COALESCE((SELECT group_concat(game_title, ' · ') FROM friend_games "
            "WHERE friend_id=f.friend_id), '') AS games "
            "FROM friends f ORDER BY f.display_name COLLATE NOCASE"
        ).fetchall()


def get_leaderboard(metric="achievements", database_path=None):
    if metric not in ("achievements", "playtime"):
        raise ValueError("Leaderboard metric must be achievements or playtime.")
    with get_connection(database_path) as connection:
        player = connection.execute(
            "SELECT COALESCE((SELECT value FROM app_settings WHERE key='display_name'), "
            "'Player') AS display_name, "
            "(SELECT COALESCE(SUM(playtime_minutes), 0) FROM games) AS playtime_minutes, "
            "(SELECT COUNT(*) FROM achievement_unlocks) AS achievement_count"
        ).fetchone()
        friends = connection.execute(
            "SELECT f.friend_id, f.display_name, f.achievement_count, "
            "f.playtime_minutes, f.is_sample, "
            "COALESCE((SELECT group_concat(game_title, ' · ') FROM friend_games "
            "WHERE friend_id=f.friend_id), '') AS games "
            "FROM friends f"
        ).fetchall()
    entries = [{
        "friend_id": None,
        "display_name": player["display_name"],
        "achievement_count": player["achievement_count"],
        "playtime_minutes": player["playtime_minutes"],
        "games": "",
        "is_sample": False,
        "is_player": True,
    }]
    entries.extend(
        {
            "friend_id": friend["friend_id"],
            "display_name": friend["display_name"],
            "achievement_count": friend["achievement_count"],
            "playtime_minutes": friend["playtime_minutes"],
            "games": friend["games"],
            "is_sample": bool(friend["is_sample"]),
            "is_player": False,
        }
        for friend in friends
    )
    score_key = "achievement_count" if metric == "achievements" else "playtime_minutes"
    entries.sort(
        key=lambda entry: (-entry[score_key], entry["display_name"].casefold())
    )
    for rank, entry in enumerate(entries, start=1):
        entry["rank"] = rank
    return entries


def log_play_session(game_id, duration_minutes, played_at, database_path=None):
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "UPDATE games SET playtime_minutes=playtime_minutes+?, "
            "updated_at=strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE game_id=?",
            (duration_minutes, game_id),
        )
        if cursor.rowcount == 0:
            return False
        connection.execute(
            "INSERT INTO play_sessions(game_id, duration_minutes, played_at) "
            "VALUES (?, ?, ?)",
            (game_id, duration_minutes, played_at),
        )
        return True


def get_statistics(database_path=None):
    today = datetime.now(timezone.utc).date()
    first_day = today - timedelta(days=6)
    with get_connection(database_path) as connection:
        totals = connection.execute(
            "SELECT COUNT(*) AS game_count, "
            "COALESCE(SUM(playtime_minutes), 0) AS playtime_minutes, "
            "SUM(status='Playing') AS playing_count, AVG(rating) AS average_rating "
            "FROM games"
        ).fetchone()
        totals = dict(totals)
        totals["achievement_count"] = connection.execute(
            "SELECT COUNT(*) AS count FROM achievement_unlocks"
        ).fetchone()["count"]
        session_rows = connection.execute(
            "SELECT substr(played_at, 1, 10) AS session_day, "
            "SUM(duration_minutes) AS minutes FROM play_sessions "
            "WHERE substr(played_at, 1, 10) BETWEEN ? AND ? "
            "GROUP BY session_day",
            (first_day.isoformat(), today.isoformat()),
        ).fetchall()
        most_played = connection.execute(
            "SELECT game_id, title, playtime_minutes FROM games "
            "WHERE playtime_minutes > 0 ORDER BY playtime_minutes DESC, "
            "title COLLATE NOCASE LIMIT 5"
        ).fetchall()
        pie_games = connection.execute(
            "SELECT game_id, title, playtime_minutes FROM games "
            "WHERE playtime_minutes > 0 ORDER BY playtime_minutes DESC, "
            "title COLLATE NOCASE"
        ).fetchall()

    daily_minutes = {
        row["session_day"]: row["minutes"] for row in session_rows
    }
    weekly_activity = []
    for offset in range(7):
        day = first_day + timedelta(days=offset)
        minutes = daily_minutes.get(day.isoformat(), 0)
        weekly_activity.append({
            "date": day.isoformat(),
            "label": day.strftime("%a"),
            "minutes": minutes,
            "bar_height": minutes,
        })
    maximum_minutes = max((day["minutes"] for day in weekly_activity), default=0)
    for day in weekly_activity:
        day["bar_height"] = (
            round(day["minutes"] * 100 / maximum_minutes)
            if maximum_minutes
            else 0
        )

    pie_games = [dict(game) for game in pie_games]
    palette = ("#818CF8", "#38BDF8", "#34D399", "#C084FC", "#FBBF24", "#F472B6")
    total_minutes = totals["playtime_minutes"]
    angle = 0.0
    gradient_segments = []
    for index, game in enumerate(pie_games):
        game["percentage"] = (
            round(game["playtime_minutes"] * 100 / total_minutes, 1)
            if total_minutes
            else 0
        )
        game["colour"] = palette[index % len(palette)]
        next_angle = angle + game["playtime_minutes"] * 360 / total_minutes
        gradient_segments.append(
            f"{game['colour']} {angle:.2f}deg {next_angle:.2f}deg"
        )
        angle = next_angle
    return {
        "totals": totals,
        "weekly_activity": weekly_activity,
        "most_played": [dict(game) for game in most_played],
        "pie_games": pie_games,
        "pie_gradient": (
            ", ".join(gradient_segments)
            if gradient_segments
            else "var(--surface-raised) 0deg 360deg"
        ),
    }


def export_data(database_path=None):
    tables = (
        "genres",
        "platforms",
        "games",
        "game_steam_data",
        "game_external_links",
        "item_categories",
        "items",
        "item_attributes",
        "achievements",
        "achievement_unlocks",
        "game_media",
        "friends",
        "friend_games",
        "play_sessions",
        "app_settings",
    )
    with get_connection(database_path) as connection:
        data = {
            table: [
                dict(row) for row in connection.execute(f"SELECT * FROM {table}")
            ]
            for table in tables
        }
    return {
        "format": "arcadium-data-export",
        "version": 1,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "data": data,
    }


SORT_OPTIONS = {
    "title-asc": ("g.title COLLATE NOCASE ASC", "Title ascending"),
    "title-desc": ("g.title COLLATE NOCASE DESC", "Title descending"),
    "rating-desc": ("g.rating IS NULL ASC, g.rating DESC", "Highest rated"),
    "rating-asc": ("g.rating IS NULL ASC, g.rating ASC", "Lowest rated"),
    "playtime-desc": ("g.playtime_minutes DESC", "Most played"),
    "playtime-asc": ("g.playtime_minutes ASC", "Least played"),
    "release-desc": ("g.release_year IS NULL ASC, g.release_year DESC", "Newest release"),
    "release-asc": ("g.release_year IS NULL ASC, g.release_year ASC", "Oldest release"),
    "recent": ("g.created_at DESC, g.game_id DESC", "Recently added"),
}


def list_games(database_path=None, search="", genre_id=None, platform_id=None,
               status="", rating=None, favourites=False, sort="title-asc"):
    clauses = []
    parameters = []
    if search:
        clauses.append("(g.title LIKE ? COLLATE NOCASE OR g.developer LIKE ? COLLATE NOCASE OR g.description LIKE ? COLLATE NOCASE)")
        term = f"%{search}%"
        parameters.extend([term, term, term])
    if genre_id:
        clauses.append("g.genre_id = ?")
        parameters.append(genre_id)
    if platform_id:
        clauses.append("g.platform_id = ?")
        parameters.append(platform_id)
    if status:
        clauses.append("g.status = ?")
        parameters.append(status)
    if rating:
        clauses.append("g.rating >= ?")
        parameters.append(rating)
    if favourites:
        clauses.append("g.is_favourite = 1")

    where_sql = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    order_sql = SORT_OPTIONS.get(sort, SORT_OPTIONS["title-asc"])[0]
    sql = (
        "SELECT g.*, ge.name AS genre_name, p.name AS platform_name, "
        "sd.app_id AS steam_app_id, sd.demo_app_id "
        "FROM games g "
        "JOIN genres ge ON ge.genre_id = g.genre_id "
        "JOIN platforms p ON p.platform_id = g.platform_id "
        "LEFT JOIN game_steam_data sd ON sd.game_id = g.game_id"
        f"{where_sql} ORDER BY {order_sql}"
    )
    with get_connection(database_path) as connection:
        return connection.execute(sql, parameters).fetchall()


def get_game(game_id, database_path=None):
    with get_connection(database_path) as connection:
        return connection.execute(
            "SELECT g.*, ge.name AS genre_name, p.name AS platform_name, "
            "sd.app_id AS steam_app_id, sd.demo_app_id, sd.store_url, "
            "sd.review_total, sd.review_positive, sd.review_negative, "
            "sd.review_score, sd.review_synced_at, sd.store_synced_at, "
            "gl.external_url AS external_game_url, "
            "gl.link_label AS external_game_label "
            "FROM games g JOIN genres ge ON ge.genre_id = g.genre_id "
            "JOIN platforms p ON p.platform_id = g.platform_id "
            "LEFT JOIN game_steam_data sd ON sd.game_id = g.game_id "
            "LEFT JOIN game_external_links gl ON gl.game_id = g.game_id "
            "WHERE g.game_id = ?", (game_id,)
        ).fetchone()


def update_steam_store_details(game_id, demo_app_id, database_path=None):
    with get_connection(database_path) as connection:
        connection.execute(
            "UPDATE game_steam_data SET demo_app_id=?, "
            "store_synced_at=strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE game_id=?",
            (demo_app_id, game_id),
        )


def update_steam_review_summary(game_id, summary, database_path=None):
    with get_connection(database_path) as connection:
        connection.execute(
            "UPDATE game_steam_data SET review_total=?, review_positive=?, "
            "review_negative=?, review_score=?, "
            "review_synced_at=strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE game_id=?",
            (
                summary["total"],
                summary["positive"],
                summary["negative"],
                summary["score"],
                game_id,
            ),
        )


def sync_steam_achievements(game_id, achievements, database_path=None):
    unlocked_count = 0
    with get_connection(database_path) as connection:
        connection.execute(
            "DELETE FROM achievements WHERE game_id=? AND source='seeded'",
            (game_id,),
        )
        current_keys = {
            row["provider_key"]
            for row in connection.execute(
                "SELECT provider_key FROM achievements "
                "WHERE game_id=? AND source='steam'",
                (game_id,),
            )
        }
        received_keys = set()
        for achievement in achievements:
            provider_key = achievement["provider_key"]
            received_keys.add(provider_key)
            connection.execute(
                "INSERT INTO achievements "
                "(game_id, title, description, is_demo, source, provider_key) "
                "VALUES (?, ?, ?, 0, 'steam', ?) "
                "ON CONFLICT(game_id, title) DO UPDATE SET "
                "description=excluded.description, is_demo=0, source='steam', "
                "provider_key=excluded.provider_key",
                (
                    game_id,
                    achievement["title"],
                    achievement["description"],
                    provider_key,
                ),
            )
            row = connection.execute(
                "SELECT achievement_id FROM achievements "
                "WHERE game_id=? AND title=?",
                (game_id, achievement["title"]),
            ).fetchone()
            if achievement["unlocked_at"]:
                unlocked_count += 1
                connection.execute(
                    "INSERT INTO achievement_unlocks (achievement_id, unlocked_at) "
                    "VALUES (?, ?) ON CONFLICT(achievement_id) DO UPDATE SET "
                    "unlocked_at=excluded.unlocked_at",
                    (row["achievement_id"], achievement["unlocked_at"]),
                )
            else:
                connection.execute(
                    "DELETE FROM achievement_unlocks WHERE achievement_id=?",
                    (row["achievement_id"],),
                )
        for provider_key in current_keys - received_keys:
            connection.execute(
                "DELETE FROM achievements WHERE game_id=? AND source='steam' "
                "AND provider_key=?",
                (game_id, provider_key),
            )
    return len(achievements), unlocked_count


def get_game_achievements(game_id, database_path=None):
    with get_connection(database_path) as connection:
        return connection.execute(
            "SELECT a.achievement_id, a.title, a.description, a.is_demo, a.source, "
            "u.unlocked_at FROM achievements a "
            "LEFT JOIN achievement_unlocks u ON u.achievement_id=a.achievement_id "
            "WHERE a.game_id=? ORDER BY u.unlocked_at IS NULL, u.unlocked_at DESC, a.title COLLATE NOCASE",
            (game_id,),
        ).fetchall()


def _arcadium_progress_rows(connection, game_id=None):
    sql = (
        "SELECT g.game_id, g.title AS game_title, g.cover_image, g.playtime_minutes, "
        "(SELECT COUNT(*) FROM achievements a WHERE a.game_id=g.game_id) "
        "AS achievement_total, "
        "(SELECT COUNT(*) FROM achievement_unlocks u "
        "JOIN achievements a ON a.achievement_id=u.achievement_id "
        "WHERE a.game_id=g.game_id) AS achievements_unlocked, "
        "(SELECT COUNT(*) FROM items i WHERE i.game_id=g.game_id) AS item_total, "
        "(SELECT COALESCE(SUM(i.quantity_owned >= i.target_quantity), 0) "
        "FROM items i WHERE i.game_id=g.game_id) AS items_completed, "
        "(SELECT COUNT(*) FROM game_media m WHERE m.game_id=g.game_id) "
        "AS media_total FROM games g"
    )
    parameters = ()
    if game_id is not None:
        sql += " WHERE g.game_id=?"
        parameters = (game_id,)
    return connection.execute(
        sql + " ORDER BY g.title COLLATE NOCASE",
        parameters,
    ).fetchall()


def _arcadium_awards_for_game(progress):
    first = progress["achievements_unlocked"] > 0
    explorer = progress["playtime_minutes"] >= 120
    collector = (
        progress["item_total"] > 0
        and progress["items_completed"] == progress["item_total"]
    )
    completionist = (
        progress["achievement_total"] > 0
        and progress["achievements_unlocked"] == progress["achievement_total"]
    )
    master = progress["media_total"] > 0
    earned = {
        "first": first,
        "explorer": explorer,
        "collector": collector,
        "completionist": completionist,
        "master": master,
    }
    return [
        {
            "key": rule["key"],
            "title": rule["title"],
            "description": rule["description"],
            "icon": rule["icon"],
            "unlocked": earned[rule["unlocked_when"]],
        }
        for rule in ARCADIUM_ACHIEVEMENT_RULES
    ]


def get_game_arcadium_achievements(game_id, database_path=None):
    with get_connection(database_path) as connection:
        rows = _arcadium_progress_rows(connection, game_id)
    if not rows:
        return []
    return _arcadium_awards_for_game(rows[0])


def get_earned_achievements_by_game(database_path=None):
    with get_connection(database_path) as connection:
        game_achievements = connection.execute(
            "SELECT g.game_id, g.title AS game_title, g.cover_image AS game_cover, "
            "a.title, a.description, a.source, u.unlocked_at FROM achievement_unlocks u "
            "JOIN achievements a ON a.achievement_id=u.achievement_id "
            "JOIN games g ON g.game_id=a.game_id "
            "ORDER BY g.title COLLATE NOCASE, u.unlocked_at DESC, "
            "a.title COLLATE NOCASE"
        ).fetchall()
        progress_rows = _arcadium_progress_rows(connection)

    groups = {}
    for achievement in game_achievements:
        group = groups.setdefault(
            achievement["game_id"],
            {
                "game_id": achievement["game_id"],
                "game_title": achievement["game_title"],
                "game_cover": achievement["game_cover"],
                "game_achievements": [],
                "arcadium_achievements": [],
            },
        )
        group["game_achievements"].append(achievement)
    for progress in progress_rows:
        earned_arcadium = [
            award for award in _arcadium_awards_for_game(progress)
            if award["unlocked"]
        ]
        if not earned_arcadium:
            continue
        group = groups.setdefault(
            progress["game_id"],
            {
                "game_id": progress["game_id"],
                "game_title": progress["game_title"],
                "game_cover": progress["cover_image"],
                "game_achievements": [],
                "arcadium_achievements": [],
            },
        )
        group["arcadium_achievements"] = earned_arcadium
    return sorted(
        groups.values(),
        key=lambda group: group["game_title"].casefold(),
    )


def create_game(values, database_path=None):
    sql = (
        "INSERT INTO games "
        "(title, genre_id, platform_id, developer, publisher, release_year, "
        "description, status, rating, playtime_minutes, review, cover_image, is_favourite) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )
    with get_connection(database_path) as connection:
        cursor = connection.execute(sql, values)
        return cursor.lastrowid


def delete_game(game_id, database_path=None):
    with get_connection(database_path) as connection:
        related = connection.execute(
            "SELECT COUNT(*) AS count FROM items WHERE game_id=?", (game_id,)
        ).fetchone()["count"]
        if related:
            return -related
        exists = connection.execute("SELECT 1 FROM games WHERE game_id=?", (game_id,)).fetchone()
        if not exists:
            return None
        return connection.execute("DELETE FROM games WHERE game_id=?", (game_id,)).rowcount


def add_game_media(game_id, original_name, stored_name, media_type, mime_type,
                   size_bytes, database_path=None):
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "INSERT INTO game_media "
            "(game_id, original_name, stored_name, media_type, mime_type, size_bytes) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (game_id, original_name, stored_name, media_type, mime_type, size_bytes),
        )
        return cursor.lastrowid


def get_game_media(game_id, database_path=None):
    with get_connection(database_path) as connection:
        return connection.execute(
            "SELECT media_id, game_id, original_name, stored_name, media_type, "
            "mime_type, size_bytes, created_at FROM game_media "
            "WHERE game_id=? ORDER BY created_at DESC, media_id DESC",
            (game_id,),
        ).fetchall()


def get_game_media_item(game_id, media_id, database_path=None):
    with get_connection(database_path) as connection:
        return connection.execute(
            "SELECT media_id, game_id, original_name, stored_name, media_type, "
            "mime_type, size_bytes, created_at FROM game_media "
            "WHERE game_id=? AND media_id=?",
            (game_id, media_id),
        ).fetchone()


def delete_game_media(game_id, media_id, database_path=None):
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "DELETE FROM game_media WHERE game_id=? AND media_id=?",
            (game_id, media_id),
        )
        return cursor.rowcount


def toggle_favourite(game_id, database_path=None):
    with get_connection(database_path) as connection:
        row = connection.execute(
            "SELECT is_favourite FROM games WHERE game_id=?", (game_id,)
        ).fetchone()
        if not row:
            return None
        new_value = 0 if row["is_favourite"] else 1
        connection.execute(
            "UPDATE games SET is_favourite=?, updated_at=? WHERE game_id=?",
            (new_value, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), game_id),
        )
        return new_value


RARITIES = ("Common", "Uncommon", "Rare", "Epic", "Legendary", "Unique", "Unclassified")
RARITY_ORDER = {name: index for index, name in enumerate(RARITIES)}

ITEM_SORT_OPTIONS = {
    "name-asc": ("i.name COLLATE NOCASE ASC", "Name ascending"),
    "name-desc": ("i.name COLLATE NOCASE DESC", "Name descending"),
    "rarity": ("CASE i.rarity WHEN 'Common' THEN 1 WHEN 'Uncommon' THEN 2 WHEN 'Rare' THEN 3 WHEN 'Epic' THEN 4 WHEN 'Legendary' THEN 5 WHEN 'Unique' THEN 6 ELSE 7 END ASC, i.name COLLATE NOCASE ASC", "Rarity"),
    "quantity-desc": ("i.quantity_owned DESC, i.name COLLATE NOCASE ASC", "Quantity owned"),
    "recent": ("i.created_at DESC, i.item_id DESC", "Recently added"),
    "status": ("CASE WHEN i.quantity_owned >= i.target_quantity THEN 1 WHEN i.quantity_owned > 0 THEN 2 ELSE 3 END, i.name COLLATE NOCASE ASC", "Collection status"),
}


def get_item_categories(database_path=None):
    with get_connection(database_path) as connection:
        return connection.execute(
            "SELECT category_id, name FROM item_categories ORDER BY name COLLATE NOCASE"
        ).fetchall()


def collection_status(item):
    quantity = item["quantity_owned"]
    target = item["target_quantity"]
    if quantity <= 0:
        return "Missing"
    if quantity >= target:
        return "Target reached"
    return "Collected"


def list_items(database_path=None, search="", game_id=None, category_id=None,
               rarity="", status="", favourites=False, sort="name-asc"):
    clauses = []
    parameters = []
    if search:
        clauses.append("(i.name LIKE ? COLLATE NOCASE OR i.description LIKE ? COLLATE NOCASE)")
        term = f"%{search}%"
        parameters.extend([term, term])
    if game_id:
        clauses.append("i.game_id = ?")
        parameters.append(game_id)
    if category_id:
        clauses.append("i.category_id = ?")
        parameters.append(category_id)
    if rarity:
        clauses.append("i.rarity = ?")
        parameters.append(rarity)
    if favourites:
        clauses.append("i.is_favourite = 1")
    if status == "Missing":
        clauses.append("i.quantity_owned = 0")
    elif status == "Collected":
        clauses.append("i.quantity_owned > 0 AND i.quantity_owned < i.target_quantity")
    elif status == "Target reached":
        clauses.append("i.quantity_owned >= i.target_quantity")

    where_sql = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    order_sql = ITEM_SORT_OPTIONS.get(sort, ITEM_SORT_OPTIONS["name-asc"])[0]
    sql = (
        "SELECT i.*, g.title AS game_name, c.name AS category_name "
        "FROM items i "
        "JOIN games g ON g.game_id=i.game_id "
        "JOIN item_categories c ON c.category_id=i.category_id"
        f"{where_sql} ORDER BY {order_sql}"
    )
    with get_connection(database_path) as connection:
        return connection.execute(sql, parameters).fetchall()


def get_item(item_id, database_path=None):
    with get_connection(database_path) as connection:
        item = connection.execute(
            "SELECT i.*, g.title AS game_name, c.name AS category_name "
            "FROM items i JOIN games g ON g.game_id=i.game_id "
            "JOIN item_categories c ON c.category_id=i.category_id "
            "WHERE i.item_id=?", (item_id,)
        ).fetchone()
        attributes = []
        if item:
            attributes = connection.execute(
                "SELECT * FROM item_attributes WHERE item_id=? "
                "ORDER BY attribute_name COLLATE NOCASE",
                (item_id,),
            ).fetchall()
        return item, attributes


def create_item(values, attributes=None, database_path=None):
    sql = (
        "INSERT INTO items "
        "(game_id, name, category_id, rarity, description, acquisition_notes, "
        "quantity_owned, target_quantity, image_path, is_favourite, notes) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )
    with get_connection(database_path) as connection:
        cursor = connection.execute(sql, values)
        item_id = cursor.lastrowid
        for name, value, unit in attributes or []:
            if name.strip():
                connection.execute(
                    "INSERT INTO item_attributes (item_id, attribute_name, attribute_value, unit) "
                    "VALUES (?, ?, ?, ?)",
                    (item_id, name.strip(), value.strip(), unit.strip() or None),
                )
        return item_id


def update_item(item_id, values, attributes=None, database_path=None):
    sql = (
        "UPDATE items SET game_id=?, name=?, category_id=?, rarity=?, description=?, "
        "acquisition_notes=?, quantity_owned=?, target_quantity=?, image_path=?, "
        "is_favourite=?, notes=?, updated_at=? WHERE item_id=?"
    )
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            sql,
            (*values, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), item_id),
        )
        connection.execute("DELETE FROM item_attributes WHERE item_id=?", (item_id,))
        for name, value, unit in attributes or []:
            if name.strip():
                connection.execute(
                    "INSERT INTO item_attributes (item_id, attribute_name, attribute_value, unit) "
                    "VALUES (?, ?, ?, ?)",
                    (item_id, name.strip(), value.strip(), unit.strip() or None),
                )
        return cursor.rowcount


def delete_item(item_id, database_path=None):
    with get_connection(database_path) as connection:
        return connection.execute("DELETE FROM items WHERE item_id=?", (item_id,)).rowcount


def toggle_item_favourite(item_id, database_path=None):
    with get_connection(database_path) as connection:
        row = connection.execute("SELECT is_favourite FROM items WHERE item_id=?", (item_id,)).fetchone()
        if not row:
            return None
        new_value = 0 if row["is_favourite"] else 1
        connection.execute(
            "UPDATE items SET is_favourite=?, updated_at=? WHERE item_id=?",
            (new_value, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), item_id),
        )
        return new_value


def update_item_quantity(item_id, quantity=None, collected=None, database_path=None):
    with get_connection(database_path) as connection:
        item = connection.execute(
            "SELECT quantity_owned, target_quantity FROM items WHERE item_id=?", (item_id,)
        ).fetchone()
        if not item:
            return None
        if quantity is not None:
            new_quantity = max(0, quantity)
        elif collected is True:
            new_quantity = max(1, item["quantity_owned"])
        else:
            new_quantity = 0
        connection.execute(
            "UPDATE items SET quantity_owned=?, updated_at=? WHERE item_id=?",
            (new_quantity, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), item_id),
        )
        return new_quantity


def get_game_collection(game_id, database_path=None):
    with get_connection(database_path) as connection:
        totals = connection.execute(
            "SELECT COUNT(*) AS total, "
            "SUM(quantity_owned > 0) AS collected, "
            "SUM(quantity_owned = 0) AS missing, "
            "SUM(quantity_owned >= target_quantity) AS target_reached "
            "FROM items WHERE game_id=?", (game_id,)
        ).fetchone()
        recent = connection.execute(
            "SELECT i.*, c.name AS category_name FROM items i "
            "JOIN item_categories c ON c.category_id=i.category_id "
            "WHERE i.game_id=? ORDER BY i.created_at DESC, i.item_id DESC LIMIT 6",
            (game_id,),
        ).fetchall()
        favourites = connection.execute(
            "SELECT i.*, c.name AS category_name FROM items i "
            "JOIN item_categories c ON c.category_id=i.category_id "
            "WHERE i.game_id=? AND i.is_favourite=1 "
            "ORDER BY i.updated_at DESC LIMIT 6",
            (game_id,),
        ).fetchall()
    total = totals["total"] or 0
    collected = totals["collected"] or 0
    return {
        "totals": totals,
        "recent": recent,
        "favourites": favourites,
        "percentage": round(collected * 100 / total, 1) if total else 0,
    }


def get_dashboard(database_path=None):
    with get_connection(database_path) as connection:
        totals = connection.execute(
            "SELECT COUNT(*) AS total, "
            "SUM(status='Playing') AS playing, "
            "SUM(status='Completed') AS completed, "
            "SUM(status='Backlog') AS backlog, "
            "SUM(is_favourite=1) AS favourites, "
            "COALESCE(SUM(playtime_minutes), 0) AS playtime, "
            "AVG(rating) AS average_rating "
            "FROM games"
        ).fetchone()
        recent = connection.execute(
            "SELECT g.*, ge.name AS genre_name, p.name AS platform_name "
            "FROM games g JOIN genres ge ON ge.genre_id=g.genre_id "
            "JOIN platforms p ON p.platform_id=g.platform_id "
            "ORDER BY g.created_at DESC, g.game_id DESC LIMIT 6"
        ).fetchall()
        playing = list_games(database_path, status="Playing")[:6] if False else connection.execute(
            "SELECT g.*, ge.name AS genre_name, p.name AS platform_name, "
            "(SELECT COUNT(*) FROM achievements a WHERE a.game_id=g.game_id) AS achievement_total, "
            "(SELECT COUNT(*) FROM achievements a JOIN achievement_unlocks u "
            "ON u.achievement_id=a.achievement_id WHERE a.game_id=g.game_id) AS achievements_unlocked "
            "FROM games g JOIN genres ge ON ge.genre_id=g.genre_id "
            "JOIN platforms p ON p.platform_id=g.platform_id "
            "WHERE g.status='Playing' ORDER BY g.updated_at DESC LIMIT 6"
        ).fetchall()
        achievement_totals = connection.execute(
            "SELECT COUNT(a.achievement_id) AS total, COUNT(u.achievement_id) AS unlocked "
            "FROM achievements a LEFT JOIN achievement_unlocks u "
            "ON u.achievement_id=a.achievement_id"
        ).fetchone()
        recent_achievements = connection.execute(
            "SELECT a.title, a.is_demo, a.source, u.unlocked_at, "
            "g.game_id, g.title AS game_title "
            "FROM achievement_unlocks u JOIN achievements a "
            "ON a.achievement_id=u.achievement_id "
            "JOIN games g ON g.game_id=a.game_id "
            "ORDER BY u.unlocked_at DESC LIMIT 5"
        ).fetchall()
        favourites = connection.execute(
            "SELECT g.*, ge.name AS genre_name, p.name AS platform_name "
            "FROM games g JOIN genres ge ON ge.genre_id=g.genre_id "
            "JOIN platforms p ON p.platform_id=g.platform_id "
            "WHERE g.is_favourite=1 ORDER BY g.updated_at DESC LIMIT 6"
        ).fetchall()
        statuses = connection.execute(
            "SELECT status, COUNT(*) AS count FROM games GROUP BY status"
        ).fetchall()
        genres = connection.execute(
            "SELECT ge.name, COUNT(*) AS count FROM games g "
            "JOIN genres ge ON ge.genre_id=g.genre_id GROUP BY ge.genre_id "
            "ORDER BY count DESC, ge.name COLLATE NOCASE"
        ).fetchall()
        item_totals = connection.execute(
            "SELECT COUNT(*) AS total, "
            "SUM(quantity_owned > 0) AS collected, "
            "SUM(quantity_owned = 0) AS missing, "
            "SUM(is_favourite=1) AS favourites "
            "FROM items"
        ).fetchone()
        recent_items = connection.execute(
            "SELECT i.*, g.title AS game_name, c.name AS category_name "
            "FROM items i JOIN games g ON g.game_id=i.game_id "
            "JOIN item_categories c ON c.category_id=i.category_id "
            "ORDER BY i.created_at DESC, i.item_id DESC LIMIT 6"
        ).fetchall()
        item_progress = connection.execute(
            "SELECT g.game_id, g.title, COUNT(i.item_id) AS total, "
            "SUM(i.quantity_owned > 0) AS collected "
            "FROM games g LEFT JOIN items i ON i.game_id=g.game_id "
            "GROUP BY g.game_id, g.title HAVING COUNT(i.item_id)>0 "
            "ORDER BY collected DESC, g.title COLLATE NOCASE"
        ).fetchall()
    total = totals["total"] or 0
    completed = totals["completed"] or 0
    item_total = item_totals["total"] or 0
    item_collected = item_totals["collected"] or 0
    return {
        "totals": totals,
        "recent": recent,
        "playing": playing,
        "achievements": achievement_totals,
        "recent_achievements": recent_achievements,
        "favourites": favourites,
        "statuses": statuses,
        "genres": genres,
        "completed_percentage": round(completed * 100 / total, 1) if total else 0,
        "item_totals": item_totals,
        "recent_items": recent_items,
        "item_progress": item_progress,
        "item_percentage": round(item_collected * 100 / item_total, 1) if item_total else 0,
    }