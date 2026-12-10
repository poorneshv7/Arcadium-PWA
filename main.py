import os
import secrets
from datetime import datetime

from flask import (Flask, abort, flash, redirect, render_template, request,
                   session, url_for)
import sqlite3

import database_manager as db


app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("ARCADIUM_SECRET_KEY", "arcadium-development-only")

STATUSES = ("Backlog", "Playing", "Completed", "Abandoned", "Wishlist")
APPROVED_COVERS = ("/static/images/placeholder.svg",)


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
    return {"csrf_token": lambda: session["csrf_token"]}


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
    release_year = parse_optional_integer(form.get("release_year"))
    description = (form.get("description") or "").strip() or None
    status = form.get("status") or "Backlog"
    rating = parse_optional_integer(form.get("rating"))
    playtime = parse_optional_integer(form.get("playtime_minutes"))
    review = (form.get("review") or "").strip() or None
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
    if review and len(review) > 3000:
        errors["review"] = "Review must be 3,000 characters or fewer."
    if status not in STATUSES:
        errors["status"] = "Choose a valid completion status."
    if rating is not None and rating not in range(1, 11):
        errors["rating"] = "Rating must be between 1 and 10."
    if release_year is not None and not 1950 <= release_year <= datetime.now().year + 5:
        errors["release_year"] = f"Release year must be between 1950 and {datetime.now().year + 5}."
    if playtime is None:
        playtime = 0
    elif playtime < 0:
        errors["playtime_minutes"] = "Playtime cannot be negative."
    if cover_image not in APPROVED_COVERS:
        errors["cover_image"] = "Choose an approved local cover."

    valid_ids = {str(row["genre_id"]) for row in db.get_genres()}
    valid_platform_ids = {str(row["platform_id"]) for row in db.get_platforms()}
    if genre_id is not None and str(genre_id) not in valid_ids:
        errors["genre_id"] = "Choose a valid genre."
    if platform_id is not None and str(platform_id) not in valid_platform_ids:
        errors["platform_id"] = "Choose a valid platform."

    values = (title, genre_id, platform_id, developer, publisher, release_year,
              description, status, rating, playtime, review, cover_image, is_favourite)
    return errors, values


@app.route("/")
def index():
    dashboard = db.get_dashboard()
    return render_template("index.html", dashboard=dashboard)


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
    sort = request.args.get("sort") or "title-asc"
    if sort not in db.SORT_OPTIONS:
        sort = "title-asc"

    games = db.list_games(
        search=search, genre_id=genre_id, platform_id=platform_id, status=status,
        rating=rating, favourites=favourites, sort=sort,
    )
    return render_template(
        "library.html", games=games, genres=db.get_genres(),
        platforms=db.get_platforms(), statuses=STATUSES,
        sort_options=db.SORT_OPTIONS, selected={
            "q": search, "genre": genre_id, "platform": platform_id, "status": status,
            "rating": rating, "favourites": favourites, "sort": sort,
        },
    )


@app.route("/games/new", methods=["GET", "POST"])
def game_new():
    if request.method == "POST":
        errors, values = validate_game(request.form)
        if errors:
            return render_template(
                "game_form.html", game=request.form, genres=db.get_genres(),
                platforms=db.get_platforms(), statuses=STATUSES,
                errors=errors, form_action=url_for("game_new"),
            ), 400
        try:
            game_id = db.create_game(values)
        except sqlite3.IntegrityError:
            flash("A game with this title is already catalogued for that platform.", "error")
            return render_template(
                "game_form.html", game=request.form, genres=db.get_genres(),
                platforms=db.get_platforms(), statuses=STATUSES,
                errors={"title": "This title and platform combination already exists."},
                form_action=url_for("game_new"),
            ), 400
        flash("Game added to your library.", "success")
        return redirect(url_for("game_detail", game_id=game_id))

    return render_template(
        "game_form.html", game=None, genres=db.get_genres(),
        platforms=db.get_platforms(), statuses=STATUSES,
        errors={}, form_action=url_for("game_new"),
    )


@app.route("/games/<int:game_id>")
def game_detail(game_id):
    game = db.get_game(game_id)
    if not game:
        abort(404)
    return render_template("game_detail.html", game=game)


@app.route("/games/<int:game_id>/edit", methods=["GET", "POST"])
def game_edit(game_id):
    game = db.get_game(game_id)
    if not game:
        abort(404)
    if request.method == "POST":
        errors, values = validate_game(request.form)
        if errors:
            return render_template(
                "game_form.html", game=request.form, genres=db.get_genres(),
                platforms=db.get_platforms(), statuses=STATUSES,
                errors=errors, form_action=url_for("game_edit", game_id=game_id),
            ), 400
        try:
            db.update_game(game_id, values)
        except sqlite3.IntegrityError:
            flash("A game with this title is already catalogued for that platform.", "error")
            return render_template(
                "game_form.html", game=request.form, genres=db.get_genres(),
                platforms=db.get_platforms(), statuses=STATUSES,
                errors={"title": "This title and platform combination already exists."},
                form_action=url_for("game_edit", game_id=game_id),
            ), 400
        flash("Game details updated.", "success")
        return redirect(url_for("game_detail", game_id=game_id))

    return render_template(
        "game_form.html", game=game, genres=db.get_genres(),
        platforms=db.get_platforms(), statuses=STATUSES,
        errors={}, form_action=url_for("game_edit", game_id=game_id),
    )


@app.route("/games/<int:game_id>/delete", methods=["POST"])
def game_delete(game_id):
    if not db.delete_game(game_id):
        abort(404)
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


@app.route("/offline")
def offline():
    return render_template("offline.html")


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


db.initialise_database()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
