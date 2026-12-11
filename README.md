# Arcadium

Arcadium is a single-user, responsive gaming catalogue built with Flask, SQLite, Jinja2,
HTML, CSS and vanilla JavaScript. It is designed as the first stage of the Phase 1
"Game Library" application and also preserves the repository's original school tutorial
under `docs/`.

## Features

- Create, view and delete games
- Track status, ratings, playtime and favourites
- Attach screenshots and supported video recordings to games
- Sync official Steam achievements and recent unlock activity for mapped games
- Browse earned game and Arcadium achievements grouped by game
- Compare achievements and playtime with locally maintained friend profiles
- Review weekly sessions, game playtime distribution and library statistics
- Log play sessions from the home-page command palette
- Adjust theme, text scale, contrast and motion preferences
- Export a JSON backup from Settings
- Show Steam review summaries and link to official Steam demo pages when available
- Open game-specific developer/publisher websites and Steam store pages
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
Achievement records are read-only in the interface. Seeded games include realistic,
game-specific achievement entries for the activity logs. A successful Steam sync replaces
those entries for that game with the achievement data returned by Steam. Game media is
stored locally under `instance/uploads/games`, with a 100 MB per-upload limit and
supported image/video formats shown on the game detail page.
The **Achievements** page groups earned achievements by game. Arcadium milestones are
derived automatically from tracked playtime, game achievement unlocks, completed item
collections and saved game media; they cannot be manually unlocked.

### Steam integration

Arcadium uses Steam's Web API for achievement definitions and a player's unlock state.
To enable this, add your 17-digit SteamID64 in **Settings**, then configure a Steam Web
API key in the server environment before starting Flask. For PowerShell:

```powershell
$env:STEAM_WEB_API_KEY = "your-key"
python main.py
```

The key is never entered in the web form or stored in SQLite. Keep the Steam profile and
game details public for achievement sync. On a mapped game's detail page, use **Sync
official Steam achievements** to import only achievements returned by Steam. Use
**Refresh Steam store data** to retrieve review summaries and official demo associations.
Each game page links to its Steam store listing when mapped, or a game-specific official
developer page otherwise. Demo links open Steam's store page; Arcadium does not host or
download game files. Steam review recommendations are shown separately from the player's
personal 1-to-10 rating.
Titles without a verified Steam app ID, or without Steam achievement data, remain
unavailable rather than receiving invented records.

### Friends, statistics and data

The leaderboard calculates your totals from your tracked library. A new local
database starts with three fictional sample friend profiles, including sample game
lists and totals, which you can edit or remove. Friend names and
achievement/playtime totals are stored locally; Arcadium does not create accounts or
sync these profiles with other people. Statistics use the playtime totals
already recorded for games. The weekly chart includes only sessions entered through
**Log play session**, so older totals are not assigned invented dates.

The Settings data manager exports a JSON backup of database records, including local
friend profiles and logged sessions. Uploaded media files and server-only API keys are
not included. Store the downloaded backup securely.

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

## Phase 2 item collections

Arcadium now includes game-specific item collections:

- 32 optional demonstration items
- Item CRUD, favourites and quantity tracking
- Search, game, category, rarity, status and favourite filters
- Item sorting, grid/list views and two-to-three item comparison
- Optional custom item attributes
- Collection statistics in the dashboard and game detail pages
- Item-related foreign-key protection

Apply the migration with:

```powershell
python -c "import database_manager as db; db.initialise_database()"
```

A pre-migration copy is stored at `instance/arcadium.phase1-backup.db`.

Seed optional demonstration items with:

```powershell
python -c "exec('import database_manager as db\nwith db.get_connection() as connection:\n    connection.executescript(open(\"database/seed_items.sql\", encoding=\"utf-8\").read())')"
```

Prefer the migration script pattern from `database_manager.initialise_database()`,
which also creates the item tables on every reproducible initialisation.

## Future roadmap

Additional platform integrations, XP, levels and platform-wide badges can be added after
the Steam data path is validated.