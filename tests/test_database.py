import tempfile
from pathlib import Path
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
            "Description", "Backlog", 8, 60, None,
            "/static/images/placeholder.svg", 0)


def test_initialisation_and_seed(test_database):
    db.initialise_database(test_database, seed=True)
    assert len(db.get_genres(test_database)) == 9
    assert len(db.get_platforms(test_database)) == 4
    assert len(db.list_games(test_database)) == 20


def test_create_retrieve_delete(test_database):
    game_id = db.create_game(valid_game(), test_database)
    assert db.get_game(game_id, test_database)["title"] == "Test Game"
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


def test_achievement_activity_is_seeded_once(test_database):
    dashboard = db.get_dashboard(test_database)
    assert dashboard["achievements"]["total"] == 40
    assert dashboard["achievements"]["unlocked"] == 20
    assert len(dashboard["recent_achievements"]) == 5
    assert all(item["source"] == "seeded" for item in dashboard["recent_achievements"])
    assert all(game["achievement_total"] == 2 for game in dashboard["playing"])
    assert all(game["achievements_unlocked"] == 1 for game in dashboard["playing"])

    before = dashboard["achievements"]["total"]
    db.initialise_database(test_database, seed=True)
    assert db.get_dashboard(test_database)["achievements"]["total"] == before


def test_all_seeded_games_have_an_official_game_page(test_database):
    games = db.list_games(test_database)
    assert len(games) == 20
    assert all(db.get_game(game["game_id"], test_database)["external_game_url"] for game in games)


def test_existing_seeded_achievement_titles_are_migrated(test_database):
    with db.get_connection(test_database) as connection:
        connection.execute(
            "UPDATE achievements SET title='Arcadium Milestone: First session', "
            "source='simulated', provider_key='ARCADIUM_FIRST_SESSION' "
            "WHERE game_id=1 AND provider_key='SEED_FIRST_SESSION'"
        )
        connection.execute(
            "UPDATE achievements SET title='Arcadium Milestone: Keep exploring', "
            "source='simulated', provider_key='ARCADIUM_KEEP_EXPLORING' "
            "WHERE game_id=1 AND provider_key='SEED_KEEP_EXPLORING'"
        )
    db.initialise_database(test_database)

    achievements = db.get_game_achievements(1, test_database)
    assert {item["title"] for item in achievements} == {
        "First Night, Safe",
        "Stone Tools Ready",
    }
    assert all(item["source"] == "seeded" for item in achievements)

