# Arcadium

Arcadium is a local, single-user game library and achievement-tracking Progressive Web
App (PWA) built with Flask, SQLite, Jinja2, HTML, CSS and vanilla JavaScript. It helps
record a catalogue, personal progress, verified Steam achievements, screenshots and
recordings, play sessions, statistics and locally maintained friend profiles.

The application has no user accounts or live friend synchronisation. It is intended for
local or trusted development use, not direct exposure to the public internet.

## Features

- Add, edit and remove games, including title, platform, genre, developer, publisher,
  release year, description, progress, rating, playtime, favourite state and cover.
- Track ownership, installation and wishlist independently. Installation is a
  **manually recorded** state; Arcadium does not inspect a device or install games.
- Search, filter and sort the library, then view it as a grid or horizontal list.
- Attach locally stored screenshots and supported video recordings to game pages.
- Link to a game's official website and, when mapped, its Steam store page and demo.
- Sync game achievements and unlock activity from Steam when the game and profile
  provide the required public data.
- Review verified Steam achievements, Arcadium milestones, local friend comparisons,
  recorded play sessions and library statistics.
- Compare achievement totals with local friends; playtime remains personal statistics
  and is not competitively ranked.
- Use a command search, keyboard-accessible responsive navigation, automatic/desktop/
  mobile interface layouts with immediate unsaved preview, and accessibility
  preferences.
- Browse a cached, read-only catalogue snapshot with local cover artwork and offline
  title search. Live details and changes still require the Flask server.
- Export database records as JSON from Settings.
- Keep item-collection tables and routes for existing data; item collections are not a
  primary navigation destination.

## Game states and achievement data

Ownership (`owned`, `not-owned`, `unknown`), installation
(`installed`, `not-installed`, `unknown`) and wishlist state are separate fields.
Existing records default to **unknown** rather than having ownership or installation
guessed. A legacy `Wishlist` progress status is migrated to the separate wishlist flag
and `Backlog` status.

Only achievements returned by Steam and stored as non-demo Steam records are presented
as verified achievements or included in verified totals. Older seeded or simulated
achievement definitions are labelled as unverified samples; their fabricated unlock
activity is removed by the migration. Achievements cannot be added or unlocked manually
in the interface. Arcadium does not claim that a Steam sync is available for every game.
Playtime is recorded by the user; Arcadium does not monitor running games.

The leaderboard's sample profiles are fictional. Other friend totals and game lists are
manually entered local data, not live service information. Comparisons are approximate.
The statistics pie chart includes playtime only for games explicitly marked as owned.

## Setup

Run the Flask server from the project root and leave its terminal open while using the
PWA. Game details and other library pages require the server; the offline page does not
provide access to the live database.

On Windows PowerShell, create and activate a virtual environment, then install the
dependencies:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

If PowerShell blocks activation, use `.\.venv\Scripts\python.exe` for the install and
startup commands instead; for example, `.\.venv\Scripts\python.exe main.py`.

For a new, empty database only, optionally seed a demonstration catalogue:

   ```powershell
   python -c "import database_manager as db; db.initialise_database(seed=True)"
   ```

This opt-in seed creates a clearly labelled demonstration profile with 20 games, nine
initially active games, varied ownership/installation/wishlist/favourite/completion
states and fictional local friends. It does not apply the demonstration states to
existing game records. The banner remains visible while that profile is active so
preset playtime and derived milestones are not mistaken for verified personal
activity. Do not seed an existing database merely to load the sample profile.

Start the server:

   ```powershell
   python main.py
   ```

Open `http://127.0.0.1:5000` in your browser. In a forwarded development environment,
open the forwarded URL for the active Flask port instead. Keep the server running; if
it has stopped, return to its terminal and start it again. After changing Python code,
stop the old server with `Ctrl+C` and restart it so the running process loads the
current routes. If the PWA shows its offline page while the server is running, refresh
the page after reconnecting so the updated service worker can take effect.

Database migrations run during application initialisation. Before upgrading an existing
`instance/arcadium.db`, stop the application and make a separate file copy, for example:

```powershell
Copy-Item instance\arcadium.db instance\arcadium.before-upgrade.db
```

Migrations do not intentionally reset existing game, friend or session records. The
wishlist migration transfers the old wishlist state. The achievement classification
migration removes unlock rows attached to seeded/simulated achievement definitions so
they are not represented as actual activity. Keep a verified database backup before
upgrading. The JSON export does not contain uploaded media files.

## Steam integration

Steam integration uses Steam's Web API for achievement definitions and a player's
unlocks, plus Steam store data where available. Add the 17-digit SteamID64 in Settings,
then set a Steam Web API key in the server environment before starting Flask:

```powershell
$env:STEAM_WEB_API_KEY = "your-key"
python main.py
```

The API key is not entered in the web form or stored in SQLite. Keep Steam profile and
game details public when syncing. Steam availability, profile privacy and Steam's own
data remain external dependencies; Arcadium is not affiliated with Steam or game
publishers. Steam's terms and service availability apply.

## Data, privacy and limitations

- Game data, friend profiles, settings, achievement records and play sessions are held in
  the local SQLite database. No Arcadium account or remote sync service is provided.
- Uploaded media is stored under `instance/uploads/games`. The per-file limit is
  100 MB; accepted formats are listed in the upload form and enforced by the server.
- The JSON data manager exports database tables, including the SteamID setting, but not
  the server-only API key or uploaded media file contents. Protect exported files as
  personal data.
- The app has no user authentication. Use it on localhost or a trusted network only.
  Public deployment requires a separate security review, production secret management,
  HTTPS, access control, and an operational backup plan.
- The service worker caches an explicit allowlist of small application assets, the
  standalone offline fallback, a read-only catalogue snapshot and the 20 bundled cover
  images (each cover is limited to 512 KiB). The snapshot exposes titles and progress
  states only; custom uploads and other media are not cached. Editable pages and forms,
  settings, CSRF-bearing content and backup downloads are never cached. Creating,
  editing, syncing, uploading and exporting require the Flask server; offline mode does
  not provide database access.

## Tests

Run the automated suite from the repository root:

```powershell
python -m pip install pytest
python -m pytest tests
```

The manual functional and accessibility checklist is in
[`docs/MANUAL_QA_CHECKLIST.md`](docs/MANUAL_QA_CHECKLIST.md). Its actual-result fields
are intentionally blank until those checks are performed.

## Project files

- `main.py` — Flask routes, validation and security headers
- `database_manager.py` — SQLite schema initialisation, migrations and data operations
- `database/` — schema, seed data and migrations
- `templates/` — accessible Jinja application pages
- `static/` — styles, JavaScript, manifest, artwork and icons
- `instance/` — local database and uploaded media; protect and back up separately
- `tests/` — database, route and integration regression tests
- `docs/` — original course resources, [data dictionary](docs/DATA_DICTIONARY.md),
  manual QA checklist and [asset attribution](docs/ASSET_ATTRIBUTION.md)

Artwork ownership and licence notes are recorded in
[`docs/ASSET_ATTRIBUTION.md`](docs/ASSET_ATTRIBUTION.md). Do not assume that locally
supplied game covers are licensed for redistribution.
