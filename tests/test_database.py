import tempfile
from pathlib import Path
from datetime import datetime, timedelta, timezone
import pytest
import database_manager as db


@pytest.fixture
def test_database(tmp_path):
    path = tmp_path / "test.db"
    db.initialise_database(path, seed=True)
    original = db.DATABASE_PATH
    db.DATABASE_PATH = path
    yield path
    db.DATABASE_PATH = original


def valid_game(title="Test Game"):
    return (title, 1, 1, "Developer", "Publisher", 2024,
            "Description", "Backlog", 8, 60, "Review",
            "/static/images/placeholder.svg", 0)


def test_initialisation_and_seed(test_database):
    db.initialise_database(test_database, seed=True)
    assert len(db.get_genres(test_database)) == 9
    assert len(db.get_platforms(test_database)) == 4
    assert len(db.list_games(test_database)) == 20


def test_create_retrieve_edit_delete(test_database):
    game_id = db.create_game(valid_game(), test_database)
    assert db.get_game(game_id, test_database)["title"] == "Test Game"
    values = valid_game("Updated Game")
    assert db.update_game(game_id, values, test_database) == 1
    assert db.get_game(game_id, test_database)["title"] == "Updated Game"
    assert db.delete_game(game_id, test_database) == 1
    assert db.get_game(game_id, test_database) is None


def test_duplicate_title_and_platform(test_database):
    db.create_game(valid_game("Duplicate"), test_database)
    with pytest.raises(Exception):
        db.create_game(valid_game("duplicate"), test_database)


def test_foreign_key_constraint(test_database):
    values = ("Invalid foreign key", 999, 999, None, None, 2024,
              None, "Backlog", None, 0, None,
              "/static/images/placeholder.svg", 0)
    with pytest.raises(Exception):
        db.create_game(values, test_database)


def test_search_filters_sort_and_dashboard(test_database):
    db.initialise_database(test_database, seed=True)
    assert db.list_games(test_database, search="mine")
    assert db.list_games(test_database, genre_id=8)
    assert db.list_games(test_database, platform_id=1)
    assert db.list_games(test_database, status="Playing")
    assert db.list_games(test_database, favourites=True)
    assert len(db.list_games(test_database, sort="rating-desc")) == 20
    dashboard = db.get_dashboard(test_database)
    assert dashboard["totals"]["total"] == 20
    assert dashboard["completed_percentage"] >= 0


def test_demo_achievement_progress_and_unlock_dates(test_database):
    dashboard = db.get_dashboard(test_database)
    assert dashboard["achievements"]["total"] == 18
    assert dashboard["achievements"]["unlocked"] == 9
    assert dashboard["recent_achievements"]
    assert all(game["achievement_total"] == 2 for game in dashboard["playing"])
    assert all(game["achievements_unlocked"] == 1 for game in dashboard["playing"])

    with db.get_connection(test_database) as connection:
        unlocks = connection.execute(
            "SELECT unlocked_at FROM achievement_unlocks"
        ).fetchall()
    now = datetime.now(timezone.utc)
    ages = [
        now - datetime.fromisoformat(row["unlocked_at"].replace("Z", "+00:00"))
        for row in unlocks
    ]
    assert len(ages) == 9
    assert all(timedelta(hours=2) <= age <= timedelta(days=7, seconds=5) for age in ages)


def test_custom_achievement_unlock_toggle(test_database):
    game_id = db.list_games(test_database)[0]["game_id"]
    achievement_id = db.create_achievement(
        game_id, "Personal milestone", "A custom objective", test_database
    )
    assert achievement_id is not None
    assert db.toggle_achievement_unlock(game_id, achievement_id, test_database) is True
    achievements = db.get_game_achievements(game_id, test_database)
    custom = next(row for row in achievements if row["achievement_id"] == achievement_id)
    assert custom["unlocked_at"] is not None
    assert db.toggle_achievement_unlock(game_id, achievement_id, test_database) is False
    assert db.toggle_achievement_unlock(game_id + 1000, achievement_id, test_database) is None