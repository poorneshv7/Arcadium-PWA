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
            "/static/images/placeholder.svg", 0,
            "unknown", "unknown", 0)


def test_initialisation_and_seed(test_database):
    db.initialise_database(test_database, seed=True)
    assert len(db.get_genres(test_database)) == 9
    assert len(db.get_platforms(test_database)) == 4
    games = db.list_games(test_database)
    assert len(games) == 20
    assert sum(game["status"] == "Playing" for game in games) == 9
    assert {game["status"] for game in games} >= {
        "Playing", "Backlog", "Completed", "Abandoned"
    }
    assert {game["ownership_status"] for game in games} == {
        "owned", "not-owned", "unknown"
    }
    assert {game["installation_status"] for game in games} == {
        "installed", "not-installed", "unknown"
    }
    assert sum(game["is_wishlisted"] for game in games) >= 1
    assert sum(game["is_favourite"] for game in games) >= 1
    assert db.get_app_settings(test_database)["demonstration_profile"] == "1"


def test_reseeding_does_not_overwrite_existing_game_state(test_database):
    with db.get_connection(test_database) as connection:
        connection.execute(
            "UPDATE games SET status='Abandoned', ownership_status='not-owned', "
            "installation_status='unknown', is_wishlisted=0 WHERE game_id=1"
        )

    db.initialise_database(test_database, seed=True)

    game = db.get_game(1, test_database)
    assert game["status"] == "Abandoned"
    assert game["ownership_status"] == "not-owned"
    assert game["installation_status"] == "unknown"
    assert game["is_wishlisted"] == 0


def test_normal_initialisation_does_not_add_sample_friends_to_existing_catalogue(tmp_path):
    database = tmp_path / "existing-user.db"
    with db.get_connection(database) as connection:
        connection.executescript(db.SCHEMA_PATH.read_text(encoding="utf-8"))
        connection.executescript(db.SEED_PATH.read_text(encoding="utf-8"))

    db.initialise_database(database)

    assert db.get_friends(database) == []
    assert db.get_app_settings(database)["demonstration_profile"] == "0"
    assert all(
        game["ownership_status"] == "unknown"
        for game in db.list_games(database)
    )

    db.initialise_database(database, seed=True)

    assert db.get_friends(database) == []
    assert db.get_app_settings(database)["demonstration_profile"] == "0"
    assert all(
        game["ownership_status"] == "unknown"
        for game in db.list_games(database)
    )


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
              "/static/images/placeholder.svg", 0,
              "unknown", "unknown", 0)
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


def test_unverified_achievements_are_not_seeded_as_activity(test_database):
    dashboard = db.get_dashboard(test_database)
    assert dashboard["achievements"]["total"] == 0
    assert dashboard["achievements"]["unlocked"] == 0
    assert dashboard["recent_achievements"] == []
    assert all(game["achievement_total"] == 0 for game in dashboard["playing"])
    assert all(game["achievements_unlocked"] == 0 for game in dashboard["playing"])

    db.initialise_database(test_database, seed=True)
    assert db.get_dashboard(test_database)["achievements"]["total"] == 0


def test_all_seeded_games_have_an_official_game_page(test_database):
    games = db.list_games(test_database)
    assert len(games) == 20
    assert all(db.get_game(game["game_id"], test_database)["external_game_url"] for game in games)


def test_sample_achievements_are_classified_and_not_counted_as_unlocks(test_database):
    with db.get_connection(test_database) as connection:
        connection.execute(
            "INSERT INTO achievements "
            "(game_id, title, description, is_demo, source, provider_key) "
            "VALUES (1, 'Illustrative example', 'Sample only.', 0, 'seeded', "
            "'SEED_EXAMPLE')"
        )
        connection.execute(
            "INSERT INTO achievement_unlocks(achievement_id, unlocked_at) "
            "SELECT achievement_id, '2026-01-01T00:00:00Z' FROM achievements "
            "WHERE game_id=1 AND provider_key='SEED_EXAMPLE'"
        )
        connection.execute(
            "INSERT INTO achievements "
            "(game_id, title, description, is_demo, source, provider_key) "
            "VALUES (1, 'Verified award', 'From Steam.', 0, 'steam', 'STEAM_1')"
        )
        connection.execute(
            "INSERT INTO achievement_unlocks(achievement_id, unlocked_at) "
            "SELECT achievement_id, '2026-01-02T00:00:00Z' FROM achievements "
            "WHERE game_id=1 AND provider_key='STEAM_1'"
        )
        connection.execute(
            "INSERT INTO achievements "
            "(game_id, title, description, is_demo, source) "
            "VALUES (1, 'Old demo record', 'Legacy unverified data.', 1, 'legacy')"
        )
        connection.execute(
            "INSERT INTO achievement_unlocks(achievement_id, unlocked_at) "
            "SELECT achievement_id, '2026-01-03T00:00:00Z' FROM achievements "
            "WHERE game_id=1 AND title='Old demo record'"
        )
    db.initialise_database(test_database)

    achievements = db.get_game_achievements(1, test_database)
    sample = next(item for item in achievements if item["title"] == "Illustrative example")
    verified = next(item for item in achievements if item["title"] == "Verified award")
    assert sample["is_demo"] == 1
    assert sample["unlocked_at"] is None
    assert verified["source"] == "steam"
    assert verified["unlocked_at"] == "2026-01-02T00:00:00Z"
    assert all(item["title"] != "Old demo record" for item in achievements)
    dashboard = db.get_dashboard(test_database)
    assert dashboard["achievements"]["unlocked"] == 1
    assert [item["title"] for item in dashboard["recent_achievements"]] == ["Verified award"]

    db.initialise_database(test_database)
    achievements = db.get_game_achievements(1, test_database)
    sample = next(item for item in achievements if item["title"] == "Illustrative example")
    verified = next(item for item in achievements if item["title"] == "Verified award")
    assert sample["is_demo"] == 1
    assert sample["unlocked_at"] is None
    assert verified["unlocked_at"] == "2026-01-02T00:00:00Z"


def test_legacy_wishlist_migration_preserves_progress_and_records(tmp_path):
    database = tmp_path / "legacy.db"
    with db.get_connection(database) as connection:
        connection.executescript(db.SCHEMA_PATH.read_text(encoding="utf-8"))
        connection.executescript(db.SEED_PATH.read_text(encoding="utf-8"))
        connection.execute(
            "UPDATE games SET status='Wishlist', playtime_minutes=315 WHERE game_id=1"
        )

    db.initialise_database(database)
    game = db.get_game(1, database)
    assert game["status"] == "Backlog"
    assert game["is_wishlisted"] == 1
    assert game["ownership_status"] == "unknown"
    assert game["installation_status"] == "unknown"
    assert game["playtime_minutes"] == 315
    assert len(db.list_games(database)) == 20


def test_leaderboard_ranks_only_achievement_totals(test_database):
    db.create_friend("More achievements", 12, 100, test_database)
    db.create_friend("More playtime", 11, 10000000, test_database)

    ranked = db.get_leaderboard(test_database)

    names = [entry["display_name"] for entry in ranked]
    assert names.index("More achievements") < names.index("More playtime")
    assert all("playtime_minutes" not in entry for entry in ranked)

