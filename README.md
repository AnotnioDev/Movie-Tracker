# Movie Tracker

Year 12 Software Engineering framework for the revised Week 1 booklet.
This is a working foundation with deliberate student tasks, not a finished
assessment submission. Keep this README with the project.

## What works now

- Home, Search scaffold and About pages, with keyboard-accessible navigation.
- Local SQLite initialisation and connection management.
- A demo catalogue that works without credentials or catalogue internet access.
- Supplied live TMDB transport and validation, plus movie-detail and genre helpers.
- Offline foundation tests, isolated from your real database.

In P2 you implement `tmdb.search_movies()`. P3 in Week 2 connects it to the
existing search route. P4 adds movie-detail pages. Watchlists, ratings,
statistics, recommendations and PWA behaviour are later work. The empty
recommendation boundary makes no API call and needs no paid account.

## Set up

Use Python 3.13 and the class-approved editor. The code also avoids features
newer than Python 3.11, but this release is checked on Python 3.13.16 and 3.12.14
on Linux. Windows and macOS commands are documented, not claimed as executed.
Open this folder, the one containing `main.py`, in your editor.

macOS, bash or zsh:

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows, PowerShell:

```powershell
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If activation scripts are blocked, use the interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

In Windows Command Prompt the activation script is
`.venv\Scripts\activate.bat`. On macOS you can use
`.venv/bin/python` directly. Do not change a managed device's execution policy
to run this project. Initial package installation requires a package source.

Copy `.env.example` to `.env`. Leave `TMDB_MODE=demo` and credentials blank.
Confirm `python -c "import sys; print(sys.executable)"` identifies `.venv`.

## Run and check

```bash
python -m uvicorn main:app --reload
```

Open http://127.0.0.1:8000/ and read the demo-mode notice. Control+C stops the
server. Use a second activated terminal or stop it before running other commands.

```bash
python -m pytest
python tmdb_check.py
python tmdb_check.py --json
```

The baseline has 28 passing foundation tests and no deliberate skips.
`tmdb_check.py` uses the supplied transport directly, so it works before P2.
Demo search for `alien` returns Alien and Aliens. Demo posters are absent by
design, so no image-host connection is required. The three-film local sample
is controlled teaching data, not a current live catalogue extract.

## P2 student task

Implement `search_movies()` in `tmdb.py` using its docstring and the booklet.
Do not replace the whole module. Run:

```bash
python -m pytest learning_tests/test_p2_search.py
python -m pytest tests learning_tests
```

The eight P2 cases initially fail with `NotImplementedError`. After a correct
implementation, the combined suite reports 36 passed. The default command
only discovers `tests/`, as declared in `pytest.ini`; it is not proof that P2
is complete. Keep acceptance tests and run the combined command thereafter.
The browser's search page remains a scaffold until P3 connects the helper.

## Optional live catalogue access

Obtain a credential only through the arrangement approved by your teacher.
Put an API Read Access Token in `TMDB_READ_ACCESS_TOKEN`, or the original
version 3 API key in `TMDB_API_KEY`. Leave the unused variable blank. A token
takes precedence if both are set. Do not paste either value into a browser URL.

```bash
python tmdb_check.py --live
```

This is a deliberate network request and tests only this script process.
It returns exit status 0 for a successful response and 1 for an expected
failure. Results and ordering can change. To use live data in the application,
set `TMDB_MODE=live` in `.env` and restart the server. Existing process
environment variables take precedence over `.env` values.

Configuration, timeouts, status failures, JSON decoding and unexpected data
shape are represented as `TmdbError`. User-facing routes should choose safe
messages instead of displaying raw diagnostics. The Requests connect/read
timeout tuple is not a total wall-clock deadline for an entire response.

## Keep credentials and generated files local

`.gitignore` excludes untracked `.env` files, databases, sidecars, caches and
`.venv`. It does not remove tracked content or make a forced add safe.

```bash
git init
git check-ignore -v .env
git ls-files .env
git status --short
```

`git ls-files .env` should print nothing. Review named files and the staged
diff before committing. The booklet supplies the first-commit commands.
A local commit is not an off-device backup. Follow the approved remote
workflow in Week 2. If a credential is exposed, coordinate revocation or
rotation with the teacher before addressing repository cleanup.

## Database behaviour

`tracker.db` is created in the project folder when the app starts. Relative
`DATABASE_PATH` values resolve from that folder, not the terminal's current
directory. `db.connection()` commits or rolls back and always closes.
`db.get_connection()` returns a raw connection that its caller must close.
`CREATE TABLE IF NOT EXISTS` is not a schema migration system.

This is a local, single-user development framework. Authentication, public
deployment, synchronisation and multi-user ownership are separate design
tasks. Do not expose a development server publicly as if those tasks were done.

## Files to read next

- `docs/INTERFACES.md`: stable contracts for the coming lessons.
- `docs/ROADMAP.md`: proposed build stages, with dependencies and evidence.
- `docs/learning_log.md`: your evidence and decisions.
- `docs/SOURCES.md`: primary documentation and the TMDB logo attribution.

Fonts use a local Avenir Next installation where available and a system
fallback otherwise. Proprietary font files are not redistributed in this archive.
