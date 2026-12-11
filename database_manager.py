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
        if seed:
            connection.executescript(SEED_PATH.read_text(encoding="utf-8"))
        _seed_demo_achievements(connection)


def _seed_demo_achievements(connection):
    playing_games = connection.execute(
        "SELECT game_id FROM games WHERE status='Playing' ORDER BY game_id"
    ).fetchall()
    unlock_ages_hours = (2, 6, 12, 24, 48, 72, 96, 120, 168)
    now = datetime.now(timezone.utc)
    for index, game in enumerate(playing_games):
        cursor = connection.execute(
            "INSERT OR IGNORE INTO achievements(game_id, title, description, is_demo) "
            "VALUES (?, ?, ?, 1)",
            (game["game_id"], "Demo: First session", "Illustrative sample objective, not an official game achievement."),
        )
        achievement = connection.execute(
            "SELECT achievement_id FROM achievements WHERE game_id=? AND title=?",
            (game["game_id"], "Demo: First session"),
        ).fetchone()
        if cursor.rowcount and achievement:
            unlocked_at = now - timedelta(hours=unlock_ages_hours[index % len(unlock_ages_hours)])
            connection.execute(
                "INSERT OR IGNORE INTO achievement_unlocks(achievement_id, unlocked_at) VALUES (?, ?)",
                (achievement["achievement_id"], unlocked_at.strftime("%Y-%m-%dT%H:%M:%SZ")),
            )
        connection.execute(
            "INSERT OR IGNORE INTO achievements(game_id, title, description, is_demo) "
            "VALUES (?, ?, ?, 1)",
            (game["game_id"], "Demo: Keep exploring", "Illustrative sample objective, not an official game achievement."),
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
        "show_recent_activity": "1",
    }
    settings.update({row["key"]: row["value"] for row in rows})
    return settings


def save_app_settings(values, database_path=None):
    allowed = {
        "display_name", "library_view", "compact_cards",
        "reduce_motion", "show_recent_activity",
    }
    with get_connection(database_path) as connection:
        for key, value in values.items():
            if key in allowed:
                connection.execute(
                    "INSERT INTO app_settings(key, value) VALUES (?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (key, value),
                )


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
        "SELECT g.*, ge.name AS genre_name, p.name AS platform_name "
        "FROM games g "
        "JOIN genres ge ON ge.genre_id = g.genre_id "
        "JOIN platforms p ON p.platform_id = g.platform_id"
        f"{where_sql} ORDER BY {order_sql}"
    )
    with get_connection(database_path) as connection:
        return connection.execute(sql, parameters).fetchall()


def get_game(game_id, database_path=None):
    with get_connection(database_path) as connection:
        return connection.execute(
            "SELECT g.*, ge.name AS genre_name, p.name AS platform_name "
            "FROM games g JOIN genres ge ON ge.genre_id = g.genre_id "
            "JOIN platforms p ON p.platform_id = g.platform_id "
            "WHERE g.game_id = ?", (game_id,)
        ).fetchone()


def get_game_achievements(game_id, database_path=None):
    with get_connection(database_path) as connection:
        return connection.execute(
            "SELECT a.achievement_id, a.title, a.description, a.is_demo, "
            "u.unlocked_at FROM achievements a "
            "LEFT JOIN achievement_unlocks u ON u.achievement_id=a.achievement_id "
            "WHERE a.game_id=? ORDER BY u.unlocked_at IS NULL, u.unlocked_at DESC, a.title COLLATE NOCASE",
            (game_id,),
        ).fetchall()


def create_achievement(game_id, title, description=None, database_path=None):
    with get_connection(database_path) as connection:
        if not connection.execute(
            "SELECT 1 FROM games WHERE game_id=?", (game_id,)
        ).fetchone():
            return None
        cursor = connection.execute(
            "INSERT INTO achievements(game_id, title, description) VALUES (?, ?, ?)",
            (game_id, title, description),
        )
        return cursor.lastrowid


def toggle_achievement_unlock(game_id, achievement_id, database_path=None):
    with get_connection(database_path) as connection:
        achievement = connection.execute(
            "SELECT u.achievement_id IS NOT NULL AS is_unlocked "
            "FROM achievements a LEFT JOIN achievement_unlocks u "
            "ON u.achievement_id=a.achievement_id "
            "WHERE a.game_id=? AND a.achievement_id=?",
            (game_id, achievement_id),
        ).fetchone()
        if not achievement:
            return None
        if achievement["is_unlocked"]:
            connection.execute(
                "DELETE FROM achievement_unlocks WHERE achievement_id=?",
                (achievement_id,),
            )
            return False
        connection.execute(
            "INSERT INTO achievement_unlocks(achievement_id, unlocked_at) VALUES (?, ?)",
            (achievement_id, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")),
        )
        return True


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


def update_game(game_id, values, database_path=None):
    sql = (
        "UPDATE games SET title=?, genre_id=?, platform_id=?, developer=?, publisher=?, "
        "release_year=?, description=?, status=?, rating=?, playtime_minutes=?, "
        "review=?, cover_image=?, is_favourite=?, updated_at=? WHERE game_id=?"
    )
    with get_connection(database_path) as connection:
        cursor = connection.execute(sql, (*values, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), game_id))
        return cursor.rowcount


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
            "SELECT a.title, a.is_demo, u.unlocked_at, g.game_id, g.title AS game_title "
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