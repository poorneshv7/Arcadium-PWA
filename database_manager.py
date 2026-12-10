import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "instance" / "arcadium.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"
SEED_PATH = BASE_DIR / "database" / "seed.sql"
ITEM_MIGRATION_PATH = BASE_DIR / "database" / "migrations" / "002_item_collections.sql"
ITEM_SEED_PATH = BASE_DIR / "database" / "seed_items.sql"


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
        if seed:
            connection.executescript(SEED_PATH.read_text(encoding="utf-8"))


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
            "SELECT g.*, ge.name AS genre_name, p.name AS platform_name "
            "FROM games g JOIN genres ge ON ge.genre_id=g.genre_id "
            "JOIN platforms p ON p.platform_id=g.platform_id "
            "WHERE g.status='Playing' ORDER BY g.updated_at DESC LIMIT 6"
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
    total = totals["total"] or 0
    completed = totals["completed"] or 0
    return {
        "totals": totals,
        "recent": recent,
        "playing": playing,
        "favourites": favourites,
        "statuses": statuses,
        "genres": genres,
        "completed_percentage": round(completed * 100 / total, 1) if total else 0,
    }