from io import BytesIO
import json
from urllib.error import HTTPError
from unittest.mock import patch

import pytest

import steam_integration


def json_response(payload):
    return BytesIO(json.dumps(payload).encode("utf-8"))


def test_player_achievement_sync_uses_steam_schema_and_unlock_state():
    schema = {
        "game": {
            "availableGameStats": {
                "achievements": [
                    {
                        "name": "ACH_WIN",
                        "displayName": "First victory",
                        "description": "Win a match.",
                    },
                    {
                        "name": "ACH_NEXT",
                        "displayName": "Next challenge",
                        "description": "",
                    },
                ]
            }
        }
    }
    player = {
        "playerstats": {
            "success": True,
            "achievements": [
                {"apiname": "ACH_WIN", "achieved": 1, "unlocktime": 1700000000},
                {"apiname": "ACH_NEXT", "achieved": 0, "unlocktime": 0},
            ],
        }
    }
    with patch(
        "steam_integration.urlopen",
        side_effect=[json_response(schema), json_response(player)],
    ):
        result = steam_integration.get_player_achievements(
            1332010, "76561198000000000", "local-test-key"
        )

    assert result[0]["title"] == "First victory"
    assert result[0]["unlocked_at"] == "2023-11-14T22:13:20Z"
    assert result[1]["unlocked_at"] is None


def test_store_details_and_reviews_are_parsed_from_steam_responses():
    store_data = {
        "1332010": {
            "success": True,
            "data": {
                "steam_appid": 1332010,
                "demos": [{"appid": 987654}],
            },
        }
    }
    reviews = {
        "query_summary": {
            "total_reviews": 20,
            "total_positive": 15,
            "total_negative": 5,
        }
    }
    with patch(
        "steam_integration.urlopen",
        side_effect=[json_response(store_data), json_response(reviews)],
    ):
        demo_app_id = steam_integration.get_store_details(1332010)
        summary = steam_integration.get_review_summary(1332010)

    assert demo_app_id == 987654
    assert summary == {
        "total": 20,
        "positive": 15,
        "negative": 5,
        "score": 75.0,
    }


def test_steam_http_errors_do_not_include_request_url():
    error = HTTPError(
        "https://api.steampowered.com/?key=private-value",
        403,
        "Forbidden",
        {},
        None,
    )
    with patch("steam_integration.urlopen", side_effect=error):
        with pytest.raises(
            steam_integration.SteamIntegrationError,
            match="Steam returned HTTP 403",
        ) as raised:
            steam_integration.get_review_summary(1332010)

    assert "private-value" not in str(raised.value)
