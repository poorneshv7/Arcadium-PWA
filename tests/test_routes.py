import pytest
import database_manager as db
import main


@pytest.fixture
def client(tmp_path):
    database = tmp_path / "routes.db"
    db.initialise_database(database, seed=True)
    original = db.DATABASE_PATH
    db.DATABASE_PATH = database
    main.app.config.update(TESTING=True, SECRET_KEY="test-secret")
    with main.app.test_client() as test_client:
        yield test_client
    db.DATABASE_PATH = original


def csrf_token(client):
    client.get("/")
    with client.session_transaction() as session:
        return session["csrf_token"]


def test_overview_and_library(client):
    assert client.get("/").status_code == 200
    response = client.get("/library")
    assert response.status_code == 200
    assert b"Game Library" in response.data


def test_create_edit_delete_and_favourite(client):
    token = csrf_token(client)
    payload = {
        "csrf_token": token,
        "title": "Route Test",
        "genre_id": "1",
        "platform_id": "1",
        "developer": "Test Developer",
        "publisher": "Test Publisher",
        "release_year": "2024",
        "description": "Test description",
        "status": "Playing",
        "rating": "9",
        "playtime_minutes": "120",
        "review": "Test review",
        "cover_image": "/static/images/placeholder.svg",
        "is_favourite": "on",
    }
    response = client.post("/games/new", data=payload)
    assert response.status_code == 302
    game = db.list_games(search="Route Test")[0]
    game_id = game["game_id"]
    assert client.get(f"/games/{game_id}").status_code == 200

    payload["title"] = "Route Test Updated"
    assert client.post(f"/games/{game_id}/edit", data=payload).status_code == 302
    assert db.get_game(game_id)["title"] == "Route Test Updated"

    assert client.post(
        f"/games/{game_id}/favourite",
        data={"csrf_token": token, "next": f"/games/{game_id}"},
    ).status_code == 302
    assert db.get_game(game_id)["is_favourite"] == 0

    assert client.post(
        f"/games/{game_id}/delete",
        data={"csrf_token": token},
    ).status_code == 302
    assert db.get_game(game_id) is None


def test_missing_game_and_invalid_csrf(client):
    assert client.get("/games/999999").status_code == 404
    assert client.post("/games/1/delete", data={"csrf_token": "wrong"}).status_code == 400


def test_combined_filters_and_invalid_sort(client):
    response = client.get("/library?q=mine&genre=8&platform=1&status=Playing&sort=not-valid")
    assert response.status_code == 200


def test_settings_page_and_save(client):
    token = csrf_token(client)
    response = client.get("/settings")
    assert response.status_code == 200
    response = client.post("/settings", data={
        "csrf_token": token,
        "display_name": "Arcadium Player",
        "library_view": "list",
        "compact_cards": "on",
        "reduce_motion": "on",
        "show_recent_activity": "on",
    })
    assert response.status_code == 302
    settings = db.get_app_settings()
    assert settings["display_name"] == "Arcadium Player"
    assert settings["library_view"] == "list"


def test_lucide_sprite_and_icon_usage(client):
    response = client.get("/static/icons/ui/lucide.svg")
    assert response.status_code == 200
    assert b'<symbol id="settings"' in response.data
    assert b'<symbol id="wifi"' in response.data
    settings_page = client.get("/settings")
    assert b"lucide-icon--settings" in settings_page.data


def test_achievement_tracking_routes_and_home_progress(client):
    homepage = client.get("/")
    assert b"achievements" in homepage.data.lower()
    assert b"Untracked" not in homepage.data
    assert b"Demo" in homepage.data

    token = csrf_token(client)
    game_id = 1
    response = client.get(f"/games/{game_id}")
    assert response.status_code == 200
    assert b"Achievement tracking" in response.data
    assert b"sample objectives" in response.data

    response = client.post(
        f"/games/{game_id}/achievements",
        data={"csrf_token": token, "title": "Personal milestone", "description": "My objective"},
    )
    assert response.status_code == 302
    achievement = next(
        row for row in db.get_game_achievements(game_id)
        if row["title"] == "Personal milestone"
    )
    response = client.post(
        f"/games/{game_id}/achievements/{achievement['achievement_id']}/toggle",
        data={"csrf_token": token},
    )
    assert response.status_code == 302
    updated = next(
        row for row in db.get_game_achievements(game_id)
        if row["achievement_id"] == achievement["achievement_id"]
    )
    assert updated["unlocked_at"] is not None
    assert client.post(
        f"/games/{game_id}/achievements",
        data={"title": "Missing CSRF"},
    ).status_code == 400