import json
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class SteamIntegrationError(Exception):
    pass


def _fetch_json(url):
    request = Request(url, headers={"User-Agent": "Arcadium/1.0"})
    try:
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise SteamIntegrationError(f"Steam returned HTTP {error.code}.") from None
    except (URLError, TimeoutError):
        raise SteamIntegrationError("Could not connect to Steam. Try again later.") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise SteamIntegrationError("Steam returned an unreadable response.") from None
    if not isinstance(payload, dict):
        raise SteamIntegrationError("Steam returned an unexpected response.")
    return payload


def get_store_details(app_id):
    query = urlencode({"appids": app_id, "cc": "AU", "l": "en"})
    payload = _fetch_json(
        f"https://store.steampowered.com/api/appdetails?{query}"
    )
    result = payload.get(str(app_id))
    if not isinstance(result, dict) or result.get("success") is not True:
        raise SteamIntegrationError("Steam could not find this game's store listing.")
    data = result.get("data")
    if not isinstance(data, dict) or data.get("steam_appid") != app_id:
        raise SteamIntegrationError("Steam returned an invalid game listing.")
    demos = data.get("demos") or []
    demo_app_id = next(
        (
            demo.get("appid")
            for demo in demos
            if isinstance(demo, dict) and isinstance(demo.get("appid"), int)
        ),
        None,
    )
    return demo_app_id


def get_review_summary(app_id):
    query = urlencode({
        "json": 1,
        "filter": "summary",
        "language": "all",
        "review_type": "all",
        "purchase_type": "all",
    })
    payload = _fetch_json(
        f"https://store.steampowered.com/appreviews/{app_id}?{query}"
    )
    summary = payload.get("query_summary")
    if not isinstance(summary, dict):
        raise SteamIntegrationError("Steam did not include a review summary.")
    try:
        total = int(summary["total_reviews"])
        positive = int(summary["total_positive"])
        negative = int(summary["total_negative"])
    except (KeyError, TypeError, ValueError):
        raise SteamIntegrationError("Steam returned an invalid review summary.") from None
    if total < 0 or positive < 0 or negative < 0:
        raise SteamIntegrationError("Steam returned an invalid review summary.")
    score = round(positive * 100 / total, 1) if total else None
    return {
        "total": total,
        "positive": positive,
        "negative": negative,
        "score": score,
    }


def get_player_achievements(app_id, steam_id, api_key):
    schema_query = urlencode({"key": api_key, "gameappid": app_id})
    schema = _fetch_json(
        "https://api.steampowered.com/ISteamUserStats/"
        f"GetSchemaForGame/v2/?{schema_query}"
    )
    game = schema.get("game")
    available_stats = game.get("availableGameStats") if isinstance(game, dict) else None
    definitions = (
        available_stats.get("achievements")
        if isinstance(available_stats, dict)
        else None
    )
    if not isinstance(definitions, list) or not definitions:
        raise SteamIntegrationError(
            "Steam does not publish achievement definitions for this game."
        )

    player_query = urlencode({
        "key": api_key,
        "steamid": steam_id,
        "appid": app_id,
        "l": "english",
    })
    player = _fetch_json(
        "https://api.steampowered.com/ISteamUserStats/"
        f"GetPlayerAchievements/v1/?{player_query}"
    )
    player_stats = player.get("playerstats")
    if not isinstance(player_stats, dict) or player_stats.get("success") is not True:
        raise SteamIntegrationError(
            "Steam could not read this profile's achievements. Check that the "
            "profile and game details are public."
        )

    player_achievements = player_stats.get("achievements")
    if not isinstance(player_achievements, list):
        raise SteamIntegrationError("Steam returned an invalid achievement list.")
    unlocked_by_key = {
        item.get("apiname"): item
        for item in player_achievements
        if isinstance(item, dict) and isinstance(item.get("apiname"), str)
    }

    results = []
    for definition in definitions:
        if not isinstance(definition, dict):
            continue
        provider_key = definition.get("name")
        title = definition.get("displayName")
        if not isinstance(provider_key, str) or not provider_key:
            raise SteamIntegrationError("Steam returned an invalid achievement ID.")
        if not isinstance(title, str) or not title.strip() or len(title) > 120:
            raise SteamIntegrationError(
                "Steam returned an achievement name Arcadium cannot display."
            )
        player_entry = unlocked_by_key.get(provider_key, {})
        unlocked_at = None
        if player_entry.get("achieved") == 1:
            try:
                unlock_time = int(player_entry["unlocktime"])
                unlocked_at = datetime.fromtimestamp(
                    unlock_time, timezone.utc
                ).strftime("%Y-%m-%dT%H:%M:%SZ")
            except (KeyError, TypeError, ValueError, OverflowError, OSError):
                raise SteamIntegrationError(
                    "Steam returned an invalid achievement unlock time."
                ) from None
        description = definition.get("description")
        if not isinstance(description, str):
            description = None
        elif len(description) > 300:
            description = description[:297].rstrip() + "..."
        results.append({
            "provider_key": provider_key,
            "title": title.strip(),
            "description": description,
            "unlocked_at": unlocked_at,
        })
    if not results:
        raise SteamIntegrationError("Steam returned no usable achievement definitions.")
    return results
