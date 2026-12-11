from io import BytesIO
import json
import re
import xml.etree.ElementTree as ET
import pytest
import database_manager as db
import main


@pytest.fixture
def client(tmp_path):
    database = tmp_path / "routes.db"
    db.initialise_database(database, seed=True)
    original = db.DATABASE_PATH
    original_media_folder = main.app.config["GAME_MEDIA_FOLDER"]
    db.DATABASE_PATH = database
    main.app.config["GAME_MEDIA_FOLDER"] = str(tmp_path / "uploads")
    main.app.config.update(TESTING=True, SECRET_KEY="test-secret")
    with main.app.test_client() as test_client:
        yield test_client
    db.DATABASE_PATH = original
    main.app.config["GAME_MEDIA_FOLDER"] = original_media_folder


def csrf_token(client):
    client.get("/")
    with client.session_transaction() as session:
        return session["csrf_token"]


def test_overview_and_library(client):
    homepage = client.get("/")
    assert homepage.status_code == 200
    assert b"Catalogued Games" in homepage.data
    assert b"Games in Library" not in homepage.data
    assert b"Demonstration profile:" in homepage.data
    response = client.get("/library")
    assert response.status_code == 200
    assert b"Game Library" in response.data


def test_all_seeded_game_artwork_is_served_locally(client):
    games = db.list_games()
    assert len(games) == 20
    for game in games:
        artwork = client.get(game["cover_image"])
        assert artwork.status_code == 200
        assert artwork.mimetype.startswith("image/")


def test_create_delete_and_favourite(client):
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
        "rating": "9.5",
        "playtime_minutes": "120",
        "cover_image": "/static/images/placeholder.svg",
        "is_favourite": "on",
    }
    response = client.post("/games/new", data=payload)
    assert response.status_code == 302
    game = db.list_games(search="Route Test")[0]
    game_id = game["game_id"]
    assert db.get_game(game_id)["rating"] == 9.5
    assert client.get(f"/games/{game_id}").status_code == 200
    assert b"9.5/10" in client.get(f"/games/{game_id}").data
    invalid_rating = dict(payload, title="Invalid Decimal Rating", rating="9.55")
    assert client.post("/games/new", data=invalid_rating).status_code == 400
    assert client.get(f"/games/{game_id}/edit").status_code == 200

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


def test_game_edit_updates_catalogue_and_personal_tracking(client):
    token = csrf_token(client)
    with db.get_connection() as connection:
        connection.execute(
            "UPDATE games SET review='Existing private value' WHERE game_id=1"
        )
    page = client.get("/games/1/edit")
    assert page.status_code == 200
    assert page.headers["Cache-Control"] == "no-store"
    assert b"Edit game" in page.data
    assert b'value="Minecraft"' in page.data

    response = client.post("/games/1/edit", data={
        "csrf_token": token,
        "title": "Updated Minecraft",
        "genre_id": "2",
        "platform_id": "2",
        "developer": "Updated Developer",
        "publisher": "Updated Publisher",
        "release_year": "2021",
        "description": "Updated description",
        "status": "Completed",
        "rating": "9.2",
        "playtime_minutes": "375",
        "cover_image": db.get_game(1)["cover_image"],
        "is_favourite": "on",
        "ownership_status": "owned",
        "installation_status": "installed",
        "is_wishlisted": "1",
    })
    assert response.status_code == 302
    game = db.get_game(1)
    assert game["title"] == "Updated Minecraft"
    assert game["genre_id"] == 2
    assert game["platform_id"] == 2
    assert game["status"] == "Completed"
    assert game["rating"] == 9.2
    assert game["playtime_minutes"] == 375
    assert game["developer"] == "Updated Developer"
    assert game["publisher"] == "Updated Publisher"
    assert game["description"] == "Updated description"
    assert game["is_favourite"] == 1
    assert game["ownership_status"] == "owned"
    assert game["installation_status"] == "installed"
    assert game["is_wishlisted"] == 1
    assert game["review"] == "Existing private value"
    detail = client.get("/games/1")
    assert b"Edit game" in detail.data
    assert b"Installed" in detail.data
    wishlist = client.get(
        "/library?ownership=owned&installation=installed&wishlist=1"
    )
    assert wishlist.status_code == 200
    assert b"Updated Minecraft" in wishlist.data
    assert b'aria-label="3 filters applied"' in wishlist.data


def test_combined_filters_and_invalid_sort(client):
    response = client.get("/library?q=mine&genre=8&platform=1&status=Playing&sort=not-valid")
    assert response.status_code == 200
    assert b'aria-label="4 filters applied"' in response.data
    assert b'Clear filters' in response.data
    assert b'<summary class="filter-menu-trigger"' in response.data


def test_settings_page_and_save(client):
    token = csrf_token(client)
    response = client.get("/settings")
    assert response.status_code == 200
    assert b"Accessibility &amp; Appearance" in response.data
    assert b"Live appearance preview" in response.data
    assert b"Interface layout" in response.data
    assert b'value="automatic"' in response.data
    response = client.post("/settings", data={
        "csrf_token": token,
        "display_name": "Arcadium Player",
        "interface_layout": "mobile",
        "library_view": "list",
        "compact_cards": "on",
        "reduce_motion": "on",
        "theme": "light",
        "text_size": "large",
        "high_contrast": "on",
        "show_recent_activity": "on",
        "steam_id": "76561198000000000",
    })
    assert response.status_code == 302
    settings = db.get_app_settings()
    assert settings["display_name"] == "Arcadium Player"
    assert settings["interface_layout"] == "mobile"
    assert settings["library_view"] == "list"
    assert settings["theme"] == "light"
    assert settings["text_size"] == "large"
    assert settings["high_contrast"] == "1"
    assert settings["steam_id"] == "76561198000000000"
    settings_page = client.get("/settings")
    assert b"Steam integration" in settings_page.data
    assert b"Data manager" in settings_page.data
    assert b'data-theme="light"' in settings_page.data
    assert b'data-interface-layout="mobile"' in settings_page.data


def test_invalid_interface_layout_falls_back_to_automatic(client):
    token = csrf_token(client)
    response = client.post("/settings", data={
        "csrf_token": token,
        "display_name": "Player",
        "interface_layout": "unsupported",
        "steam_id": "",
    })
    assert response.status_code == 302
    assert db.get_app_settings()["interface_layout"] == "automatic"


def test_settings_reject_invalid_steam_id(client):
    token = csrf_token(client)
    response = client.post("/settings", data={
        "csrf_token": token,
        "display_name": "Player",
        "steam_id": "not-a-steamid",
    })
    assert response.status_code == 400
    assert b"SteamID64 must contain exactly 17 digits." in response.data


def test_lucide_sprite_and_icon_usage(client):
    sprite_path = db.BASE_DIR / "static" / "icons" / "ui" / "lucide.svg"
    response = client.get("/static/icons/ui/lucide.svg")
    assert response.status_code == 200
    sprite = ET.fromstring(response.data)
    symbols = {
        element.attrib["id"]
        for element in sprite.iter()
        if element.tag.endswith("symbol")
    }
    template_icons = set()
    for template_path in (db.BASE_DIR / "templates").rglob("*.html"):
        template_icons.update(
            re.findall(
                r"\bicon\(['\"]([a-z0-9-]+)['\"]",
                template_path.read_text(encoding="utf-8"),
            )
        )
    template_icons.update(
        rule["icon"] for rule in db.ARCADIUM_ACHIEVEMENT_RULES
    )
    assert template_icons <= symbols
    assert sprite_path.exists()
    settings_page = client.get("/settings")
    assert b"lucide-icon--settings" in settings_page.data


def test_mobile_navigation_and_offline_cache_are_bounded(client):
    homepage = client.get("/")
    assert b'id="mobile-more-trigger"' in homepage.data
    assert b'aria-controls="mobile-more-menu"' in homepage.data
    assert b'id="mobile-more-menu" aria-label="More destinations" hidden' in homepage.data
    script = client.get("/serviceworker.js").get_data(as_text=True)
    assert 'const CACHE_NAME = "arcadium-shell-v11"' in script
    assert '"/offline"' in script
    assert '"/offline/catalogue"' in script
    assert "MAX_COVER_BYTES = 512 * 1024" in script
    assert 'if (!CACHEABLE_ASSETS.has(url.pathname)) return;' in script
    assert 'caches.match("/offline")' in script
    assert "response.status >= 500" not in script
    assert '"/library"' not in script
    assert '"/settings/data/export"' not in script
    assert '"/instance/uploads/' not in script

    snapshot = client.get("/offline/catalogue")
    assert snapshot.status_code == 200
    assert snapshot.data.count(b'class="offline-game-card"') == 20
    assert b"Read-only offline snapshot" in snapshot.data
    assert b"Search games" in snapshot.data
    assert b"Demonstration profile:" in snapshot.data
    assert b"csrf_token" not in snapshot.data
    assert b"<form" not in snapshot.data
    assert b'href="/games/' not in snapshot.data
    with db.get_connection() as connection:
        connection.execute(
            "UPDATE games SET cover_image=? WHERE game_id=1",
            ("/instance/uploads/private-upload.jpg",),
        )
    refreshed_snapshot = client.get("/offline/catalogue")
    assert b"private-upload.jpg" not in refreshed_snapshot.data
    assert b"/static/images/placeholder.svg" in refreshed_snapshot.data
    assert client.get("/offline").status_code == 200
    assert b"Browse the offline catalogue" in client.get("/offline").data

    offline_search = client.get("/static/js/offline-catalogue.js")
    assert offline_search.status_code == 200
    assert b"toLocaleLowerCase" in offline_search.data

    css = client.get("/static/css/style.css").get_data(as_text=True)
    assert 'body[data-interface-layout="desktop"] .sidebar { display:flex;' in css
    settings = client.get("/settings")
    assert b"Layout choices preview immediately" in settings.data
    app_script = client.get("/static/js/app.js").get_data(as_text=True)
    assert "document.body.dataset.interfaceLayout = control.value" in app_script


def test_leaderboard_friend_profiles_are_local_and_ranked(client):
    token = csrf_token(client)
    response = client.get("/leaderboard")
    assert response.status_code == 200
    assert b"Playtime remains available for personal statistics but is not ranked here." in response.data
    assert b">Playtime</a>" not in response.data
    assert client.get("/leaderboard?metric=playtime").status_code == 302
    assert b"Local friend profiles" in response.data
    assert b"Friend totals are entered manually" in response.data
    assert b"Sample profiles are fictional examples" in response.data

    response = client.post("/friends", data={
        "csrf_token": token,
        "display_name": "Alex",
        "achievement_count": "500",
        "playtime_minutes": "10000000",
    })
    assert response.status_code == 302
    friend = db.get_friends()[0]
    assert friend["display_name"] == "Alex"
    assert db.get_leaderboard()[0]["display_name"] == "Alex"

    response = client.post(
        f"/friends/{friend['friend_id']}/update",
        data={
            "csrf_token": token,
            "display_name": "Alex Updated",
            "achievement_count": "2",
            "playtime_minutes": "30",
        },
    )
    assert response.status_code == 302
    assert db.get_friends()[0]["display_name"] == "Alex Updated"
    assert client.post(
        f"/friends/{friend['friend_id']}/delete",
        data={"csrf_token": token},
    ).status_code == 302
    assert all(profile["display_name"] != "Alex Updated" for profile in db.get_friends())


def test_sample_friends_have_games_and_rank_above_player(client):
    response = client.get("/leaderboard")
    assert response.status_code == 200
    friends = [entry for entry in db.get_leaderboard() if entry["is_sample"]]
    assert len(friends) == 3
    assert all(friend["games"] for friend in friends)
    assert db.get_leaderboard()[0]["is_sample"]
    assert b"Fictional sample games:" in response.data
    assert b"Apex Legends" in response.data


def test_leaderboard_uses_shared_competition_ranks_for_ties(client):
    db.create_friend("Zero-score friend", 0, 0)
    ranked = db.get_leaderboard()
    player = next(entry for entry in ranked if entry["is_player"])
    friend = next(entry for entry in ranked if entry["display_name"] == "Zero-score friend")
    assert player["rank"] == friend["rank"]


def test_statistics_play_sessions_and_pie_chart(client):
    before = db.get_game(1)["playtime_minutes"]
    with db.get_connection() as connection:
        connection.execute(
            "UPDATE games SET ownership_status='owned' WHERE game_id=1"
        )
    token = csrf_token(client)
    response = client.get("/statistics")
    assert response.status_code == 200
    assert b"Playtime by game" in response.data
    assert b"Weekly gaming activity" in response.data
    assert b"conic-gradient" in response.data

    response = client.post("/play-sessions", data={
        "csrf_token": token,
        "game_id": "1",
        "duration_minutes": "60",
    })
    assert response.status_code == 302
    assert db.get_game(1)["playtime_minutes"] == before + 60
    statistics = db.get_statistics()
    assert sum(day["minutes"] for day in statistics["weekly_activity"]) == 60
    assert sum(game["percentage"] for game in statistics["pie_games"]) == pytest.approx(100)

    response = client.post("/play-sessions", data={
        "csrf_token": token,
        "game_id": "1",
        "duration_minutes": "1441",
    })
    assert response.status_code == 302
    assert db.get_game(1)["playtime_minutes"] == before + 60


def test_data_manager_exports_json_backup(client):
    page = client.get("/settings/data")
    assert page.status_code == 200
    assert page.headers["Cache-Control"] == "no-store"
    assert b"Download JSON backup" in page.data
    response = client.get("/settings/data/export")
    assert response.status_code == 200
    assert response.mimetype == "application/json"
    assert "attachment; filename=" in response.headers["Content-Disposition"]
    assert response.headers["Cache-Control"] == "no-store"
    export = json.loads(response.data)
    assert export["format"] == "arcadium-data-export"
    assert "games" in export["data"]
    assert "friends" in export["data"]
    assert "friend_games" in export["data"]
    assert "play_sessions" in export["data"]
    assert "STEAM_WEB_API_KEY" not in response.data.decode()


def test_home_command_palette_and_play_session_form(client):
    response = client.get("/")
    assert response.status_code == 200
    for action in (
        b"Search games",
        b"Add game",
        b"Log play session",
        b"View achievements",
        b"Open wishlist",
        b"View statistics",
    ):
        assert action in response.data
    assert b"Search Arcadium commands" in response.data
    assert b'id="command-suggestions" hidden' in response.data
    assert b"play-session-dialog" in response.data


def test_achievement_tracking_routes_and_home_progress(client):
    homepage = client.get("/")
    assert b"achievements" in homepage.data.lower()
    assert b"Untracked" not in homepage.data
    assert b"Recent achievements" in homepage.data
    assert b"Arcadium activity" not in homepage.data
    assert b"First Night, Safe" not in homepage.data
    assert b"No verified achievement activity recorded yet" in homepage.data
    achievement_page = client.get("/achievements")
    assert achievement_page.status_code == 200
    assert achievement_page.data.count(b'href="/achievements"') == 2
    assert b"First Night, Safe" not in achievement_page.data
    assert b"Arcadium achievements" in achievement_page.data
    groups = db.get_earned_achievements_by_game()
    assert [group["game_title"] for group in groups] == sorted(
        group["game_title"] for group in groups
    )

    token = csrf_token(client)
    game_id = 1
    response = client.get(f"/games/{game_id}")
    assert response.status_code == 200
    assert b"Achievement tracking" in response.data
    assert b"Arcadium achievements" in response.data
    assert b"Example milestones from the demonstration profile" in response.data
    for title in (
        b"First milestone",
        b"Explorer",
        b"Collector",
        b"Completionist",
        b"Master explorer",
    ):
        assert title in response.data
    assert b"Achievement activity log" in response.data
    assert b"Arcadium activity" not in response.data
    assert b"Unverified sample achievements" not in response.data
    assert b"Add achievement" not in response.data
    assert b"Mark unlocked" not in response.data
    assert client.post(
        f"/games/{game_id}/achievements",
        data={"csrf_token": token, "title": "Personal milestone"},
    ).status_code == 404
    assert client.post(
        f"/games/{game_id}/achievements/1/toggle",
        data={"csrf_token": token},
    ).status_code == 404


def test_unverified_sample_achievement_is_separate_from_activity(client):
    with db.get_connection() as connection:
        connection.execute(
            "INSERT INTO achievements "
            "(game_id, title, description, is_demo, source, provider_key) "
            "VALUES (1, 'Sample only award', 'Illustrative data.', 0, 'seeded', "
            "'SEED_ROUTE_SAMPLE')"
        )
        connection.execute(
            "INSERT INTO achievement_unlocks(achievement_id, unlocked_at) "
            "SELECT achievement_id, '2026-01-01T00:00:00Z' FROM achievements "
            "WHERE provider_key='SEED_ROUTE_SAMPLE'"
        )
    db.initialise_database()

    detail = client.get("/games/1")
    assert detail.status_code == 200
    assert b"Unverified sample achievements" in detail.data
    assert b"Sample only award" in detail.data
    assert b"Not verified by Steam" in detail.data
    assert b"2026-01-01" not in detail.data
    assert b"Sample only award" not in client.get("/").data
    assert b"Sample only award" not in client.get("/achievements").data
    assert db.get_dashboard()["achievements"]["unlocked"] == 0


def test_arcadium_explorer_badge_uses_playtime_threshold(client):
    with db.get_connection() as connection:
        connection.execute(
            "UPDATE games SET playtime_minutes=119 WHERE game_id=1"
        )
    awards = {
        award["key"]: award
        for award in db.get_game_arcadium_achievements(1)
    }
    assert awards["explorer"]["unlocked"] is False

    with db.get_connection() as connection:
        connection.execute(
            "UPDATE games SET playtime_minutes=120 WHERE game_id=1"
        )
    awards = {
        award["key"]: award
        for award in db.get_game_arcadium_achievements(1)
    }
    assert awards["explorer"]["unlocked"] is True


def test_game_info_table_has_icons_and_no_reviews(client):
    response = client.get("/games/1")
    assert response.status_code == 200
    assert b"game-info-table" in response.data
    assert b"game-info-label--developer" in response.data
    assert b"Personal review" not in response.data
    assert b"Edit game" in response.data
    assert b"Ownership" in response.data
    assert b"Installation" in response.data
    assert b"Wishlist" in response.data
    assert b"Official game website" in response.data
    assert b"minecraft.net/en-us/store/minecraft-java-bedrock-edition-pc" in response.data


def test_demo_visit_options_are_visible_on_game_pages(client):
    steam_game = client.get("/games/2")
    assert b"Game demo" in steam_game.data
    assert b"Browse Steam demos for Terraria" in steam_game.data
    assert b"category1=998&amp;term=Terraria" in steam_game.data

    non_steam_game = client.get("/games/1")
    assert b"Check the official website for a demo" in non_steam_game.data
    assert b"Official game website" in non_steam_game.data


def test_steam_store_sync_displays_only_returned_data(client, monkeypatch):
    token = csrf_token(client)
    monkeypatch.setattr(main, "get_store_details", lambda _app_id: 12345)
    monkeypatch.setattr(
        main,
        "get_review_summary",
        lambda _app_id: {
            "total": 12,
            "positive": 9,
            "negative": 3,
            "score": 75.0,
        },
    )
    response = client.post(
        "/games/2/steam-store-sync",
        data={"csrf_token": token},
    )
    assert response.status_code == 302
    game = db.get_game(2)
    assert game["demo_app_id"] == 12345
    assert game["review_total"] == 12
    assert game["review_positive"] == 9
    assert b"75.0% positive" in client.get("/games/2").data
    detail = client.get("/games/2")
    assert b"Visit demo page" in detail.data
    assert b"/app/12345/" in detail.data
    assert b"Visit demo page" in client.get("/library").data


def test_steam_achievement_sync_imports_provider_data(client, monkeypatch):
    token = csrf_token(client)
    db.save_app_settings({"steam_id": "76561198000000000"})
    monkeypatch.setenv("STEAM_WEB_API_KEY", "test-key")
    monkeypatch.setattr(
        main,
        "get_player_achievements",
        lambda _app_id, _steam_id, _api_key: [
            {
                "provider_key": "ACH_WIN",
                "title": "First victory",
                "description": "Win a match.",
                "unlocked_at": "2025-01-02T03:04:05Z",
            },
            {
                "provider_key": "ACH_LOCKED",
                "title": "Future challenge",
                "description": None,
                "unlocked_at": None,
            },
        ],
    )
    response = client.post(
        "/games/2/steam-achievements-sync",
        data={"csrf_token": token},
    )
    assert response.status_code == 302
    achievements = db.get_game_achievements(2)
    by_title = {item["title"]: item for item in achievements}
    assert by_title["First victory"]["source"] == "steam"
    assert by_title["First victory"]["unlocked_at"] == "2025-01-02T03:04:05Z"
    assert by_title["Future challenge"]["unlocked_at"] is None
    assert all(item["source"] == "steam" for item in achievements)


def test_steam_achievement_sync_requires_local_api_key(client, monkeypatch):
    token = csrf_token(client)
    monkeypatch.delenv("STEAM_WEB_API_KEY", raising=False)
    db.save_app_settings({"steam_id": "76561198000000000"})
    response = client.post(
        "/games/2/steam-achievements-sync",
        data={"csrf_token": token},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Set STEAM_WEB_API_KEY in the server environment" in response.data


def test_game_media_upload_serve_and_delete(client):
    token = csrf_token(client)
    upload_response = client.post(
        "/games/1/media",
        data={
            "csrf_token": token,
            "media_file": (BytesIO(b"\x89PNG\r\n\x1a\nvalid-test-png-data"), "capture.png"),
        },
        content_type="multipart/form-data",
    )
    assert upload_response.status_code == 302
    media = db.get_game_media(1)
    assert len(media) == 1
    assert media[0]["media_type"] == "image"

    detail = client.get("/games/1")
    assert b"Screenshots and recordings" in detail.data
    assert b"capture.png" in detail.data

    served = client.get(f"/games/1/media/{media[0]['media_id']}")
    assert served.status_code == 200
    assert served.mimetype == "image/png"
    assert served.headers["X-Content-Type-Options"] == "nosniff"
    assert served.headers["Cache-Control"] == "private, no-store"
    served.close()

    deleted = client.post(
        f"/games/1/media/{media[0]['media_id']}/delete",
        data={"csrf_token": token},
    )
    assert deleted.status_code == 302
    assert db.get_game_media(1) == []


def test_reject_invalid_game_media(client):
    token = csrf_token(client)
    response = client.post(
        "/games/1/media",
        data={
            "csrf_token": token,
            "media_file": (BytesIO(b"<script>alert(1)</script>"), "not-image.png"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    assert db.get_game_media(1) == []