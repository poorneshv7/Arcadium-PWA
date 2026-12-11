import os
import re
import secrets
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
from urllib.parse import quote_plus
from uuid import uuid4

from flask import (Flask, abort, flash, redirect, render_template, request,
                   send_from_directory, session, url_for)
import sqlite3
from werkzeug.utils import secure_filename

import database_manager as db
from steam_integration import (
    SteamIntegrationError,
    get_player_achievements,
    get_review_summary,
    get_store_details,
)


app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("ARCADIUM_SECRET_KEY", "arcadium-development-only")
app.config["GAME_MEDIA_FOLDER"] = str(db.BASE_DIR / "instance" / "uploads" / "games")
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

STATUSES = ("Backlog", "Playing", "Completed", "Abandoned")
OWNERSHIP_STATUSES = ("owned", "not-owned", "unknown")
INSTALLATION_STATUSES = ("installed", "not-installed", "unknown")
APPROVED_COVERS = ("/static/images/placeholder.svg",)
APPROVED_GAME_COVER_DIR = "static/images/games"
OFFLINE_CATALOGUE_COVER_PATHS = frozenset({
    "/static/images/games/apex.jpg",
    "/static/images/games/cod mw4.jpg",
    "/static/images/games/cs2.jpg",
    "/static/images/games/cyberpunk2077.jpg",
    "/static/images/games/dota2.jpg",
    "/static/images/games/eldenring.jpg",
    "/static/images/games/eurotruck.jpg",
    "/static/images/games/forza.jpg",
    "/static/images/games/gta5.png",
    "/static/images/games/gta6.webp",
    "/static/images/games/marvel rivals.jpg",
    "/static/images/games/miencraft.jpg",
    "/static/images/games/overwatch.jpg",
    "/static/images/games/rainbow6.jpg",
    "/static/images/games/rdr2.jpg",
    "/static/images/games/stray.jpg",
    "/static/images/games/terraria.jpg",
    "/static/images/games/trackmania.jpg",
    "/static/images/games/valorant.jpg",
    "/static/images/games/warframe.jpg",
})
RARITIES = ("Common", "Uncommon", "Rare", "Epic", "Legendary", "Unique", "Unclassified")
APPROVED_ITEM_IMAGES = ("/static/images/items/placeholder.svg",)
ALLOWED_MEDIA_TYPES = {
    ".jpg": ("image", "image/jpeg"),
    ".jpeg": ("image", "image/jpeg"),
    ".png": ("image", "image/png"),
    ".gif": ("image", "image/gif"),
    ".webp": ("image", "image/webp"),
    ".mp4": ("video", "video/mp4"),
    ".m4v": ("video", "video/x-m4v"),
    ".mov": ("video", "video/quicktime"),
    ".webm": ("video", "video/webm"),
}


@app.before_request
def ensure_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    if request.method == "POST":
        supplied = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        if not supplied or supplied != session["csrf_token"]:
            abort(400, description="The form security token is missing or invalid.")


@app.context_processor
def template_helpers():
    return {
        "csrf_token": lambda: session["csrf_token"],
        "app_settings": db.get_app_settings(),
    }


@app.after_request
def prevent_private_response_caching(response):
    disposition = response.headers.get("Content-Disposition", "")
    if response.mimetype == "text/html" or disposition.lower().startswith("attachment"):
        response.headers["Cache-Control"] = "no-store"
    return response


def parse_optional_integer(value):
    value = (value or "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def validate_game(form):
    errors = {}
    title = (form.get("title") or "").strip()
    genre_id = parse_optional_integer(form.get("genre_id"))
    platform_id = parse_optional_integer(form.get("platform_id"))
    developer = (form.get("developer") or "").strip() or None
    publisher = (form.get("publisher") or "").strip() or None
    release_year_value = (form.get("release_year") or "").strip()
    release_year = parse_optional_integer(release_year_value)
    description = (form.get("description") or "").strip() or None
    status = form.get("status") or "Backlog"
    ownership_status = form.get("ownership_status") or "unknown"
    installation_status = form.get("installation_status") or "unknown"
    wishlist_value = form.get("is_wishlisted", "0")
    is_wishlisted = 1 if wishlist_value == "1" else 0
    rating_value = (form.get("rating") or "").strip()
    rating = None
    if rating_value:
        try:
            decimal_rating = Decimal(rating_value)
        except InvalidOperation:
            decimal_rating = None
        if (decimal_rating is None or not decimal_rating.is_finite() or
                not Decimal("1") <= decimal_rating <= Decimal("10") or
                decimal_rating != decimal_rating.quantize(Decimal("0.1"))):
            errors["rating"] = "Enter a rating from 1.0 to 10.0 in 0.1 increments."
        else:
            rating = float(decimal_rating)
    playtime = parse_optional_integer(form.get("playtime_minutes"))
    is_favourite = 1 if form.get("is_favourite") else 0
    cover_image = form.get("cover_image") or "/static/images/placeholder.svg"

    if not title:
        errors["title"] = "Enter a game title."
    elif len(title) > 150:
        errors["title"] = "The title must be 150 characters or fewer."
    if genre_id is None:
        errors["genre_id"] = "Choose a valid genre."
    if platform_id is None:
        errors["platform_id"] = "Choose a valid platform."
    if developer and len(developer) > 150:
        errors["developer"] = "Developer must be 150 characters or fewer."
    if publisher and len(publisher) > 150:
        errors["publisher"] = "Publisher must be 150 characters or fewer."
    if description and len(description) > 2000:
        errors["description"] = "Description must be 2,000 characters or fewer."
    if status not in STATUSES:
        errors["status"] = "Choose a valid completion status."
    if ownership_status not in OWNERSHIP_STATUSES:
        errors["ownership_status"] = "Choose a valid ownership state."
    if installation_status not in INSTALLATION_STATUSES:
        errors["installation_status"] = "Choose a valid installation state."
    if wishlist_value not in ("0", "1"):
        errors["is_wishlisted"] = "Choose a valid wishlist state."
    if release_year_value and release_year is None:
        errors["release_year"] = "Enter a whole-number release year."
    elif release_year is not None and not 1950 <= release_year <= datetime.now().year + 5:
        errors["release_year"] = f"Release year must be between 1950 and {datetime.now().year + 5}."
    playtime_value = (form.get("playtime_minutes") or "").strip()
    if playtime is None and playtime_value:
        errors["playtime_minutes"] = "Enter playtime as a whole number of minutes."
    elif playtime is None:
        playtime = 0
    elif playtime < 0:
        errors["playtime_minutes"] = "Playtime cannot be negative."
    if cover_image not in APPROVED_COVERS:
        relative = cover_image.removeprefix("/static/")
        cover_path = app.static_folder + "/" + relative
        if not (cover_image.startswith("/static/images/games/") and
                os.path.basename(cover_image) == cover_image.rsplit("/", 1)[-1] and
                os.path.isfile(cover_path)):
            errors["cover_image"] = "Choose an approved local cover."

    valid_ids = {str(row["genre_id"]) for row in db.get_genres()}
    valid_platform_ids = {str(row["platform_id"]) for row in db.get_platforms()}
    if genre_id is not None and str(genre_id) not in valid_ids:
        errors["genre_id"] = "Choose a valid genre."
    if platform_id is not None and str(platform_id) not in valid_platform_ids:
        errors["platform_id"] = "Choose a valid platform."

    values = (title, genre_id, platform_id, developer, publisher, release_year,
              description, status, rating, playtime, None, cover_image, is_favourite,
              ownership_status, installation_status, is_wishlisted)
    return errors, values


def inspect_game_media(upload):
    extension = Path(upload.filename).suffix.lower()
    media_type = ALLOWED_MEDIA_TYPES.get(extension)
    if not media_type:
        raise ValueError("Choose a JPG, PNG, GIF or WEBP image, or an MP4, M4V, MOV or WEBM video.")

    header = upload.stream.read(16)
    upload.stream.seek(0)
    valid_header = (
        (extension in (".jpg", ".jpeg") and header.startswith(b"\xff\xd8\xff")) or
        (extension == ".png" and header.startswith(b"\x89PNG\r\n\x1a\n")) or
        (extension == ".gif" and header[:6] in (b"GIF87a", b"GIF89a")) or
        (extension == ".webp" and header[:4] == b"RIFF" and header[8:12] == b"WEBP") or
        (extension in (".mp4", ".m4v", ".mov") and header[4:8] == b"ftyp") or
        (extension == ".webm" and header.startswith(b"\x1a\x45\xdf\xa3"))
    )
    if not valid_header:
        raise ValueError("The file contents do not match a supported image or video format.")

    original_name = secure_filename(upload.filename)[:255]
    return original_name or f"game-media{extension}", media_type


def game_media_path(game_id, stored_name):
    return Path(app.config["GAME_MEDIA_FOLDER"]) / str(game_id) / stored_name


def validate_item(form):
    errors = {}
    name = (form.get("name") or "").strip()
    game_id = parse_optional_integer(form.get("game_id"))
    category_id = parse_optional_integer(form.get("category_id"))
    rarity = form.get("rarity") or "Unclassified"
    description = (form.get("description") or "").strip() or None
    acquisition_notes = (form.get("acquisition_notes") or "").strip() or None
    owned = parse_optional_integer(form.get("quantity_owned"))
    target = parse_optional_integer(form.get("target_quantity"))
    image_path = form.get("image_path") or "/static/images/items/placeholder.svg"
    favourite = 1 if form.get("is_favourite") else 0
    notes = (form.get("notes") or "").strip() or None

    if not name or len(name) > 150:
        errors["name"] = "Enter an item name of 150 characters or fewer."
    if game_id is None:
        errors["game_id"] = "Choose a valid game."
    if category_id is None:
        errors["category_id"] = "Choose a valid category."
    if rarity not in RARITIES:
        errors["rarity"] = "Choose a valid rarity."
    if description and len(description) > 2000:
        errors["description"] = "Description must be 2,000 characters or fewer."
    if acquisition_notes and len(acquisition_notes) > 2000:
        errors["acquisition_notes"] = "Acquisition notes must be 2,000 characters or fewer."
    if notes and len(notes) > 3000:
        errors["notes"] = "Personal notes must be 3,000 characters or fewer."
    owned = 0 if owned is None else owned
    target = 1 if target is None else target
    if owned < 0:
        errors["quantity_owned"] = "Owned quantity cannot be negative."
    if target <= 0:
        errors["target_quantity"] = "Target quantity must be positive."
    if image_path not in APPROVED_ITEM_IMAGES:
        errors["image_path"] = "Choose an approved local item image."

    if game_id is not None and not db.get_game(game_id):
        errors["game_id"] = "Choose a valid game."
    valid_categories = {str(row["category_id"]) for row in db.get_item_categories()}
    if category_id is not None and str(category_id) not in valid_categories:
        errors["category_id"] = "Choose a valid category."

    attribute_names = form.getlist("attribute_name")
    attribute_values = form.getlist("attribute_value")
    attribute_units = form.getlist("attribute_unit")
    attributes = []
    for index in range(max(len(attribute_names), len(attribute_values), len(attribute_units))):
        attr_name = attribute_names[index].strip() if index < len(attribute_names) else ""
        attr_value = attribute_values[index].strip() if index < len(attribute_values) else ""
        attr_unit = attribute_units[index].strip() if index < len(attribute_units) else ""
        if attr_name or attr_value:
            if not attr_name or not attr_value:
                errors["attributes"] = "Give every attribute a name and value."
            elif len(attr_name) > 100 or len(attr_value) > 300 or len(attr_unit) > 50:
                errors["attributes"] = "Attribute names, values and units are too long."
            else:
                attributes.append((attr_name, attr_value, attr_unit))

    values = (game_id, name, category_id, rarity, description, acquisition_notes,
              owned, target, image_path, favourite, notes)
    return errors, values, attributes


@app.route("/")
def index():
    dashboard = db.get_dashboard()
    return render_template(
        "index.html",
        dashboard=dashboard,
        games=db.list_games(sort="title-asc"),
    )


@app.route("/achievements")
def achievements_page():
    achievement_groups = db.get_earned_achievements_by_game()
    return render_template(
        "achievements.html",
        achievement_groups=achievement_groups,
    )


@app.route("/leaderboard")
def leaderboard_page():
    metric = request.args.get("metric", "achievements")
    if metric != "achievements":
        return redirect(url_for("leaderboard_page"))
    leaderboard = db.get_leaderboard()
    return render_template(
        "leaderboard.html",
        leaderboard=leaderboard,
        podium=leaderboard[:3],
        remaining=leaderboard[3:],
        friends=db.get_friends(),
    )


@app.route("/friends", methods=["POST"])
def friend_create():
    name = (request.form.get("display_name") or "").strip()
    achievement_count = parse_optional_integer(request.form.get("achievement_count"))
    playtime_minutes = parse_optional_integer(request.form.get("playtime_minutes"))
    if (
        not name
        or len(name) > 40
        or achievement_count is None
        or playtime_minutes is None
        or achievement_count < 0
        or achievement_count > 1_000_000
        or playtime_minutes < 0
        or playtime_minutes > 10_000_000
    ):
        flash(
            "Enter a name, up to 1,000,000 achievements and up to 10,000,000 playtime minutes.",
            "error",
        )
        return redirect(url_for("leaderboard_page"))
    try:
        db.create_friend(name, achievement_count, playtime_minutes)
    except sqlite3.IntegrityError:
        flash("A local friend profile with that name already exists.", "error")
        return redirect(url_for("leaderboard_page"))
    flash("Friend profile added. Their totals are stored locally.", "success")
    return redirect(url_for("leaderboard_page"))


@app.route("/friends/<int:friend_id>/update", methods=["POST"])
def friend_update(friend_id):
    name = (request.form.get("display_name") or "").strip()
    achievement_count = parse_optional_integer(request.form.get("achievement_count"))
    playtime_minutes = parse_optional_integer(request.form.get("playtime_minutes"))
    if (
        not name
        or len(name) > 40
        or achievement_count is None
        or playtime_minutes is None
        or achievement_count < 0
        or achievement_count > 1_000_000
        or playtime_minutes < 0
        or playtime_minutes > 10_000_000
    ):
        flash(
            "Enter a name, up to 1,000,000 achievements and up to 10,000,000 playtime minutes.",
            "error",
        )
        return redirect(url_for("leaderboard_page"))
    try:
        updated = db.update_friend(
            friend_id, name, achievement_count, playtime_minutes
        )
    except sqlite3.IntegrityError:
        flash("A local friend profile with that name already exists.", "error")
        return redirect(url_for("leaderboard_page"))
    if not updated:
        abort(404)
    flash("Friend profile updated.", "success")
    return redirect(url_for("leaderboard_page"))


@app.route("/friends/<int:friend_id>/delete", methods=["POST"])
def friend_delete(friend_id):
    if not db.delete_friend(friend_id):
        abort(404)
    flash("Friend profile removed.", "success")
    return redirect(url_for("leaderboard_page"))


@app.route("/statistics")
def statistics_page():
    return render_template("statistics.html", statistics=db.get_statistics())


@app.route("/play-sessions", methods=["POST"])
def play_session_create():
    game_id = parse_optional_integer(request.form.get("game_id"))
    duration_minutes = parse_optional_integer(request.form.get("duration_minutes"))
    if (
        game_id is None
        or duration_minutes is None
        or duration_minutes < 1
        or duration_minutes > 1440
    ):
        flash("Choose a game and enter a session duration from 1 to 1440 minutes.", "error")
        return redirect(url_for("index"))
    played_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not db.log_play_session(game_id, duration_minutes, played_at):
        abort(404)
    flash("Play session saved and game playtime updated.", "success")
    return redirect(url_for("statistics_page"))


@app.route("/settings/data")
def data_manager_page():
    return render_template("data_manager.html")


@app.route("/settings/data/export")
def data_export():
    payload = json.dumps(db.export_data(), ensure_ascii=False, indent=2)
    response = app.response_class(payload, mimetype="application/json")
    export_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    response.headers["Content-Disposition"] = (
        f'attachment; filename="arcadium-backup-{export_date}.json"'
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/library")
@app.route("/games")
def library():
    search = (request.args.get("q") or "").strip()
    try:
        genre_id = int(request.args.get("genre")) if request.args.get("genre") else None
    except ValueError:
        genre_id = None
    try:
        platform_id = int(request.args.get("platform")) if request.args.get("platform") else None
    except ValueError:
        platform_id = None
    status = request.args.get("status") or ""
    if status not in ("", *STATUSES):
        status = ""
    try:
        rating = int(request.args.get("rating")) if request.args.get("rating") else None
    except ValueError:
        rating = None
    if rating not in (None, *range(1, 11)):
        rating = None
    favourites = request.args.get("favourites") == "1"
    ownership = request.args.get("ownership") or ""
    if ownership not in ("", *OWNERSHIP_STATUSES):
        ownership = ""
    installation = request.args.get("installation") or ""
    if installation not in ("", *INSTALLATION_STATUSES):
        installation = ""
    wishlist_value = request.args.get("wishlist")
    wishlist = int(wishlist_value) if wishlist_value in ("0", "1") else None
    sort = request.args.get("sort") or "title-asc"
    if sort not in db.SORT_OPTIONS:
        sort = "title-asc"

    games = db.list_games(
        search=search, genre_id=genre_id, platform_id=platform_id, status=status,
        rating=rating, favourites=favourites, sort=sort, ownership=ownership,
        installation=installation, wishlist=wishlist,
    )
    return render_template(
        "library.html", games=games, genres=db.get_genres(),
        platforms=db.get_platforms(), statuses=STATUSES,
        sort_options=db.SORT_OPTIONS, selected={
            "q": search, "genre": genre_id, "platform": platform_id, "status": status,
            "rating": rating, "favourites": favourites, "sort": sort,
            "ownership": ownership, "installation": installation,
            "wishlist": "" if wishlist is None else str(wishlist),
        },
        active_filter_count=sum(
            bool(value) for value in (
                search, genre_id, platform_id, status, rating,
                ownership, installation,
            )
        ) + int(wishlist is not None),
    )


@app.route("/games/new", methods=["GET", "POST"])
def game_new():
    if request.method == "POST":
        errors, values = validate_game(request.form)
        if errors:
            return render_template(
                "game_form.html", game=request.form, genres=db.get_genres(),
                platforms=db.get_platforms(), statuses=STATUSES,
                ownership_statuses=OWNERSHIP_STATUSES,
                installation_statuses=INSTALLATION_STATUSES,
                errors=errors, form_action=url_for("game_new"),
            ), 400
        try:
            game_id = db.create_game(values)
        except sqlite3.IntegrityError:
            flash("A game with this title is already catalogued for that platform.", "error")
            return render_template(
                "game_form.html", game=request.form, genres=db.get_genres(),
                platforms=db.get_platforms(), statuses=STATUSES,
                ownership_statuses=OWNERSHIP_STATUSES,
                installation_statuses=INSTALLATION_STATUSES,
                errors={"title": "This title and platform combination already exists."},
                form_action=url_for("game_new"),
            ), 400
        flash("Game added to your library.", "success")
        return redirect(url_for("game_detail", game_id=game_id))

    return render_template(
        "game_form.html", game=None, genres=db.get_genres(),
        platforms=db.get_platforms(), statuses=STATUSES,
        ownership_statuses=OWNERSHIP_STATUSES,
        installation_statuses=INSTALLATION_STATUSES,
        errors={}, form_action=url_for("game_new"),
    )


@app.route("/games/<int:game_id>/edit", methods=["GET", "POST"])
def game_edit(game_id):
    existing_game = db.get_game(game_id)
    if not existing_game:
        abort(404)
    form_action = url_for("game_edit", game_id=game_id)

    if request.method == "POST":
        errors, values = validate_game(request.form)
        game_form = request.form.to_dict()
        game_form["game_id"] = game_id
        if errors:
            return render_template(
                "game_form.html", game=game_form, genres=db.get_genres(),
                platforms=db.get_platforms(), statuses=STATUSES,
                ownership_statuses=OWNERSHIP_STATUSES,
                installation_statuses=INSTALLATION_STATUSES,
                errors=errors, form_action=form_action,
            ), 400
        try:
            updated = db.update_game(game_id, values)
        except sqlite3.IntegrityError:
            return render_template(
                "game_form.html", game=game_form, genres=db.get_genres(),
                platforms=db.get_platforms(), statuses=STATUSES,
                ownership_statuses=OWNERSHIP_STATUSES,
                installation_statuses=INSTALLATION_STATUSES,
                errors={"title": "This title and platform combination already exists."},
                form_action=form_action,
            ), 400
        if not updated:
            abort(404)
        flash("Game details updated.", "success")
        return redirect(url_for("game_detail", game_id=game_id))

    return render_template(
        "game_form.html", game=existing_game, genres=db.get_genres(),
        platforms=db.get_platforms(), statuses=STATUSES,
        ownership_statuses=OWNERSHIP_STATUSES,
        installation_statuses=INSTALLATION_STATUSES,
        errors={}, form_action=form_action,
    )


@app.route("/games/<int:game_id>")
def game_detail(game_id):
    game = db.get_game(game_id)
    if not game:
        abort(404)
    collection = db.get_game_collection(game_id)
    all_achievements = db.get_game_achievements(game_id)
    achievements = [
        achievement for achievement in all_achievements
        if achievement["source"] == "steam" and not achievement["is_demo"]
    ]
    sample_achievements = [
        achievement for achievement in all_achievements
        if achievement["is_demo"] or achievement["source"] in ("seeded", "simulated")
    ]
    arcadium_achievements = db.get_game_arcadium_achievements(game_id)
    achievement_activity = [
        achievement for achievement in achievements if achievement["unlocked_at"]
    ]
    media = db.get_game_media(game_id)
    steam_id_configured = bool(db.get_app_settings()["steam_id"].strip())
    steam_api_key_configured = bool(
        os.environ.get("STEAM_WEB_API_KEY", "").strip()
    )
    steam_demo_search_url = (
        "https://store.steampowered.com/search/?category1=998&term="
        + quote_plus(game["title"])
    )
    return render_template(
        "game_detail.html", game=game, collection=collection,
        achievements=achievements, sample_achievements=sample_achievements,
        achievement_total=len(achievements),
        achievement_unlocked=sum(
            bool(achievement["unlocked_at"]) for achievement in achievements
        ),
        arcadium_achievements=arcadium_achievements,
        media=media,
        achievement_activity=achievement_activity,
        steam_id_configured=steam_id_configured,
        steam_api_key_configured=steam_api_key_configured,
        steam_demo_search_url=steam_demo_search_url,
    )


@app.route("/games/<int:game_id>/steam-store-sync", methods=["POST"])
def steam_store_sync(game_id):
    game = db.get_game(game_id)
    if not game:
        abort(404)
    if not game["steam_app_id"]:
        flash("This game has no verified Steam store listing.", "error")
        return redirect(url_for("game_detail", game_id=game_id))
    try:
        demo_app_id = get_store_details(game["steam_app_id"])
    except SteamIntegrationError as error:
        flash(str(error), "error")
        return redirect(url_for("game_detail", game_id=game_id))

    db.update_steam_store_details(game_id, demo_app_id)
    try:
        summary = get_review_summary(game["steam_app_id"])
    except SteamIntegrationError as error:
        app.logger.warning(
            "Steam review summary unavailable for app %s: %s",
            game["steam_app_id"],
            error,
        )
        flash(
            "Steam store details were refreshed, but its review summary was "
            f"unavailable: {error}",
            "error",
        )
    else:
        db.update_steam_review_summary(game_id, summary)
        flash("Steam store details and review summary were refreshed.", "success")
    return redirect(url_for("game_detail", game_id=game_id))


@app.route("/games/<int:game_id>/steam-achievements-sync", methods=["POST"])
def steam_achievements_sync(game_id):
    game = db.get_game(game_id)
    if not game:
        abort(404)
    if not game["steam_app_id"]:
        flash("This game has no verified Steam listing.", "error")
        return redirect(url_for("game_detail", game_id=game_id))
    steam_id = db.get_app_settings()["steam_id"].strip()
    api_key = os.environ.get("STEAM_WEB_API_KEY", "").strip()
    if not steam_id:
        flash("Add your SteamID64 in Settings before syncing achievements.", "error")
        return redirect(url_for("settings"))
    if not api_key:
        flash(
            "Set STEAM_WEB_API_KEY in the server environment and restart Arcadium. "
            "The API key is never entered into or stored by the app.",
            "error",
        )
        return redirect(url_for("game_detail", game_id=game_id))
    try:
        achievements = get_player_achievements(
            game["steam_app_id"], steam_id, api_key
        )
    except SteamIntegrationError as error:
        flash(str(error), "error")
    else:
        total, unlocked = db.sync_steam_achievements(game_id, achievements)
        flash(
            f"Synced {total} official Steam achievements; {unlocked} unlocked.",
            "success",
        )
    return redirect(url_for("game_detail", game_id=game_id))


@app.route("/games/<int:game_id>/media", methods=["POST"])
def game_media_upload(game_id):
    if not db.get_game(game_id):
        abort(404)
    upload = request.files.get("media_file")
    if not upload or not upload.filename:
        flash("Choose a screenshot or video to upload.", "error")
        return redirect(url_for("game_detail", game_id=game_id))
    try:
        original_name, (media_type, mime_type) = inspect_game_media(upload)
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("game_detail", game_id=game_id))

    stored_name = f"{uuid4().hex}{Path(original_name).suffix.lower()}"
    destination = game_media_path(game_id, stored_name)
    destination.parent.mkdir(parents=True, exist_ok=True)
    upload.save(destination)
    try:
        db.add_game_media(
            game_id, original_name, stored_name, media_type, mime_type,
            destination.stat().st_size,
        )
    except sqlite3.Error:
        try:
            destination.unlink()
        except FileNotFoundError:
            pass
        raise
    flash("Media added to this game.", "success")
    return redirect(url_for("game_detail", game_id=game_id))


@app.route("/games/<int:game_id>/media/<int:media_id>")
def game_media_file(game_id, media_id):
    media_file = db.get_game_media_item(game_id, media_id)
    if not media_file:
        abort(404)
    response = send_from_directory(
        Path(app.config["GAME_MEDIA_FOLDER"]) / str(game_id),
        media_file["stored_name"],
        mimetype=media_file["mime_type"],
        as_attachment=False,
        conditional=True,
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "private, no-store"
    return response


@app.route("/games/<int:game_id>/media/<int:media_id>/delete", methods=["POST"])
def game_media_delete(game_id, media_id):
    media_file = db.get_game_media_item(game_id, media_id)
    if not media_file:
        abort(404)
    if not db.delete_game_media(game_id, media_id):
        abort(404)
    try:
        game_media_path(game_id, media_file["stored_name"]).unlink()
    except FileNotFoundError:
        pass
    flash("Media removed from this game.", "success")
    return redirect(url_for("game_detail", game_id=game_id))


@app.route("/games/<int:game_id>/delete", methods=["POST"])
def game_delete(game_id):
    media_files = db.get_game_media(game_id)
    result = db.delete_game(game_id)
    if result is None:
        abort(404)
    if result < 0:
        flash("Delete the game’s associated items first. The game was not deleted.", "error")
        return redirect(url_for("game_detail", game_id=game_id))
    for media_file in media_files:
        try:
            game_media_path(game_id, media_file["stored_name"]).unlink()
        except FileNotFoundError:
            pass
    flash("Game removed from your library.", "success")
    return redirect(url_for("library"))


@app.route("/games/<int:game_id>/favourite", methods=["POST"])
def game_favourite(game_id):
    result = db.toggle_favourite(game_id)
    if result is None:
        abort(404)
    flash("Added to favourites." if result else "Removed from favourites.", "success")
    next_url = request.form.get("next") or url_for("game_detail", game_id=game_id)
    return redirect(next_url)


@app.route("/items")
def items():
    search = (request.args.get("q") or "").strip()
    try:
        game_id = int(request.args.get("game")) if request.args.get("game") else None
    except ValueError:
        game_id = None
    try:
        category_id = int(request.args.get("category")) if request.args.get("category") else None
    except ValueError:
        category_id = None
    rarity = request.args.get("rarity") or ""
    if rarity not in ("", *RARITIES):
        rarity = ""
    status = request.args.get("status") or ""
    if status not in ("", "Missing", "Collected", "Target reached"):
        status = ""
    favourites = request.args.get("favourites") == "1"
    sort = request.args.get("sort") or "name-asc"
    if sort not in db.ITEM_SORT_OPTIONS:
        sort = "name-asc"
    catalogue = db.list_items(
        search=search, game_id=game_id, category_id=category_id,
        rarity=rarity, status=status, favourites=favourites, sort=sort,
    )
    return render_template(
        "items.html", items=catalogue, games=db.list_games(sort="title-asc"),
        categories=db.get_item_categories(), rarities=RARITIES,
        statuses=("Missing", "Collected", "Target reached"),
        sort_options=db.ITEM_SORT_OPTIONS,
        selected={"q": search, "game": game_id, "category": category_id,
                  "rarity": rarity, "status": status, "favourites": favourites, "sort": sort},
    )


@app.route("/items/new", methods=["GET", "POST"])
def item_new():
    preselected_game = parse_optional_integer(request.args.get("game"))
    if request.method == "POST":
        errors, values, attributes = validate_item(request.form)
        if errors:
            return render_template(
                "item_form.html", item=request.form, attributes=request.form.getlist("attribute_name"),
                attribute_values=request.form.getlist("attribute_value"),
                attribute_units=request.form.getlist("attribute_unit"),
                games=db.list_games(sort="title-asc"), categories=db.get_item_categories(),
                rarities=RARITIES, errors=errors, form_action=url_for("item_new"),
            ), 400
        try:
            item_id = db.create_item(values, attributes)
        except sqlite3.IntegrityError:
            flash("This item name is already used for the selected game.", "error")
            return render_template(
                "item_form.html", item=request.form, attributes=request.form.getlist("attribute_name"),
                attribute_values=request.form.getlist("attribute_value"),
                attribute_units=request.form.getlist("attribute_unit"),
                games=db.list_games(sort="title-asc"), categories=db.get_item_categories(),
                rarities=RARITIES, errors={"name": "Duplicate item name for this game."},
                form_action=url_for("item_new"),
            ), 400
        flash("Item added to the collection.", "success")
        return redirect(url_for("item_detail", item_id=item_id))

    item = None
    if preselected_game:
        item = {"game_id": preselected_game}
    return render_template(
        "item_form.html", item=item, attributes=[], attribute_values=[],
        attribute_units=[], games=db.list_games(sort="title-asc"),
        categories=db.get_item_categories(), rarities=RARITIES,
        errors={}, form_action=url_for("item_new"),
    )


@app.route("/items/<int:item_id>")
def item_detail(item_id):
    item, attributes = db.get_item(item_id)
    if not item:
        abort(404)
    return render_template(
        "item_detail.html", item=item, attributes=attributes,
        status=db.collection_status(item),
    )


@app.route("/items/<int:item_id>/edit", methods=["GET", "POST"])
def item_edit(item_id):
    item, attributes = db.get_item(item_id)
    if not item:
        abort(404)
    if request.method == "POST":
        errors, values, submitted_attributes = validate_item(request.form)
        if errors:
            return render_template(
                "item_form.html", item=request.form,
                attributes=request.form.getlist("attribute_name"),
                attribute_values=request.form.getlist("attribute_value"),
                attribute_units=request.form.getlist("attribute_unit"),
                games=db.list_games(sort="title-asc"), categories=db.get_item_categories(),
                rarities=RARITIES, errors=errors,
                form_action=url_for("item_edit", item_id=item_id),
            ), 400
        try:
            db.update_item(item_id, values, submitted_attributes)
        except sqlite3.IntegrityError:
            flash("This item name is already used for the selected game.", "error")
            return redirect(url_for("item_edit", item_id=item_id))
        flash("Item details updated.", "success")
        return redirect(url_for("item_detail", item_id=item_id))

    return render_template(
        "item_form.html", item=item,
        attributes=[attribute["attribute_name"] for attribute in attributes],
        attribute_values=[attribute["attribute_value"] for attribute in attributes],
        attribute_units=[attribute["unit"] or "" for attribute in attributes],
        games=db.list_games(sort="title-asc"), categories=db.get_item_categories(),
        rarities=RARITIES, errors={}, form_action=url_for("item_edit", item_id=item_id),
    )


@app.route("/items/<int:item_id>/delete", methods=["POST"])
def item_delete(item_id):
    if not db.delete_item(item_id):
        abort(404)
    flash("Item removed from the collection.", "success")
    return redirect(url_for("items"))


@app.route("/items/<int:item_id>/favourite", methods=["POST"])
def item_favourite(item_id):
    result = db.toggle_item_favourite(item_id)
    if result is None:
        abort(404)
    flash("Added to favourites." if result else "Removed from favourites.", "success")
    return redirect(request.form.get("next") or url_for("item_detail", item_id=item_id))


@app.route("/items/<int:item_id>/quantity", methods=["POST"])
def item_quantity(item_id):
    quantity = parse_optional_integer(request.form.get("quantity"))
    collected = request.form.get("collected")
    result = db.update_item_quantity(
        item_id,
        quantity=quantity,
        collected=True if collected == "1" else (False if collected == "0" else None),
    )
    if result is None:
        abort(404)
    flash("Collection quantity updated.", "success")
    return redirect(request.form.get("next") or url_for("item_detail", item_id=item_id))


@app.route("/items/compare")
def item_compare():
    ids = request.args.getlist("items")
    selected = []
    game_id = None
    for raw_id in ids[:3]:
        try:
            item_id = int(raw_id)
        except ValueError:
            continue
        item, attributes = db.get_item(item_id)
        if item:
            if game_id is None:
                game_id = item["game_id"]
            if item["game_id"] == game_id:
                selected.append({"item": item, "attributes": attributes})
    return render_template("item_compare.html", selected=selected)


@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        display_name = (request.form.get("display_name") or "Player").strip()
        steam_id = (request.form.get("steam_id") or "").strip()
        if len(display_name) > 40:
            flash("Display name must be 40 characters or fewer.", "error")
            return render_template(
                "settings.html", settings=db.get_app_settings(),
                steam_api_key_configured=bool(
                    os.environ.get("STEAM_WEB_API_KEY", "").strip()
                ),
            ), 400
        if steam_id and not re.fullmatch(r"\d{17}", steam_id):
            flash("SteamID64 must contain exactly 17 digits.", "error")
            return render_template(
                "settings.html", settings=db.get_app_settings(),
                steam_api_key_configured=bool(
                    os.environ.get("STEAM_WEB_API_KEY", "").strip()
                ),
            ), 400
        library_view = request.form.get("library_view") or "grid"
        if library_view not in ("grid", "list"):
            library_view = "grid"
        interface_layout = request.form.get("interface_layout", "automatic")
        if interface_layout not in ("automatic", "desktop", "mobile"):
            interface_layout = "automatic"
        theme = request.form.get("theme", "dark")
        if theme not in ("dark", "light", "system"):
            theme = "dark"
        text_size = request.form.get("text_size", "default")
        if text_size not in ("default", "large", "extra-large"):
            text_size = "default"
        db.save_app_settings({
            "display_name": display_name or "Player",
            "interface_layout": interface_layout,
            "library_view": library_view,
            "compact_cards": "1" if request.form.get("compact_cards") else "0",
            "reduce_motion": "1" if request.form.get("reduce_motion") else "0",
            "theme": theme,
            "text_size": text_size,
            "high_contrast": "1" if request.form.get("high_contrast") else "0",
            "show_recent_activity": "1" if request.form.get("show_recent_activity") else "0",
            "steam_id": steam_id,
        })
        flash("Settings saved.", "success")
        return redirect(url_for("settings"))
    return render_template(
        "settings.html",
        settings=db.get_app_settings(),
        steam_api_key_configured=bool(
            os.environ.get("STEAM_WEB_API_KEY", "").strip()
        ),
    )


@app.route("/offline")
def offline():
    return render_template("offline.html")


@app.route("/offline/catalogue")
def offline_catalogue():
    games = []
    placeholder = url_for("static", filename="images/placeholder.svg")
    for row in db.list_games(sort="title-asc"):
        game = dict(row)
        if game["cover_image"] not in OFFLINE_CATALOGUE_COVER_PATHS:
            game["cover_image"] = placeholder
        games.append(game)
    return render_template("offline_catalogue.html", games=games)


@app.route("/serviceworker.js")
def serviceworker():
    return app.send_static_file("js/serviceworker.js")


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


@app.errorhandler(400)
def bad_request(error):
    flash(error.description, "error")
    return render_template("404.html", title="Invalid request", message=error.description), 400


@app.errorhandler(413)
def upload_too_large(_error):
    message = "Uploads must be 100 MB or smaller."
    return render_template("404.html", title="Upload too large", message=message), 413


db.initialise_database()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
