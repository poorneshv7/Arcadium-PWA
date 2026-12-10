# Arcadium

Arcadium is a single-user, responsive gaming catalogue built with Flask, SQLite, Jinja2,
HTML, CSS and vanilla JavaScript. It is designed as the first stage of the Phase 1
"Game Library" application and also preserves the repository's original school tutorial
under `docs/`.

## Features

- Create, view, edit and delete games
- Track status, ratings, playtime, reviews and favourites
- Combined search, genre, platform, status and rating filters
- Sorting and a grid/list catalogue view
- Database-derived overview statistics
- Responsive desktop and mobile navigation
- CSRF protection and server-side validation
- Offline fallback and a root-scoped service worker
- Install prompt support on browsers that expose `beforeinstallprompt`

## Technology

- Python and Flask
- SQLite
- Jinja2
- HTML5 and CSS3
- Vanilla JavaScript
- Web App Manifest and Service Worker

## Setup

1. Create or select a Python 3 virtual environment.
2. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   python -m pip install pytest
   ```

3. Initialise and optionally seed the database:

   ```powershell
   python -c "import database_manager as db; db.initialise_database(); db.initialise_database(seed=True)"
   ```

4. Start the application:

   ```powershell
   python main.py
   ```

5. Open `http://localhost:5000`.

Database initialisation does not erase existing records. The demonstration seed uses
`INSERT OR IGNORE`, so it can be run repeatedly without duplicating catalogue entries.

## Tests

Run the isolated temporary-database tests with:

```powershell
python -m pytest tests
```

## Directory structure

- `main.py`: Flask routes and server-side validation
- `database_manager.py`: SQLite connections and database operations
- `database/schema.sql`: Relational schema
- `database/seed.sql`: Optional demonstration dataset
- `instance/arcadium.db`: Generated application database
- `templates/`: Jinja2 application pages
- `static/`: Styles, JavaScript, manifest, images and icons
- `tests/`: Database and route tests
- `docs/`: Original tutorial and extension activities

## Offline limitations

The service worker caches the application shell and previously fetched catalogue pages
and assets. It does not run Flask or SQLite in the browser. Form submissions and other
state-changing operations require an active server and are disabled or clearly
unavailable while offline.

## Assets

The Arcadium logo and cover placeholder are original local SVG assets. PWA PNG icons are
generated representations of the same original geometric logo. No external game artwork
is hotlinked. See `docs/ASSET_ATTRIBUTION.md` for the attribution record.

## Future roadmap

Phase 1 provides the game catalogue foundation. Item collections, achievements,
completion analysis and progression analytics are intentionally outside this release.