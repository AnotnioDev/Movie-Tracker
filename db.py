"""SQLite connection management. Add parameterised queries here from P5."""
from contextlib import contextmanager
import sqlite3
from settings import BASE_DIR, database_path

VALID_STATUSES = ("watchlist", "watched")

SORT_OPTIONS = {
    "title": "m.title COLLATE NOCASE",
    "year": "m.year DESC, m.title",
    "rating": "r.stars DESC, m.title",
    "saved": "m.saved_at DESC",
}

def get_connection():
    """Return an open connection. The caller must close it."""
    conn = sqlite3.connect(database_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

@contextmanager
def connection():
    """Commit on success, roll back on error, and always close."""
    conn = get_connection()
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def init_db():
    """Create missing tables. This is not a migration system."""
    with connection() as conn:
        conn.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))


def _rows(cursor):
    """Convert sqlite3.Row objects into plain dicts for templates and JSON."""
    return [dict(row) for row in cursor.fetchall()]


def save_movie(movie: dict):
    """Save a movie to the watchlist. Saving twice is harmless (OR IGNORE)."""
    with connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO movies (tmdb_id, title, year, overview, poster_url) "
            "VALUES (?, ?, ?, ?, ?)",
            (movie["tmdb_id"], movie["title"], movie.get("year", ""),
             movie.get("overview", ""), movie.get("poster_url")),
        )


def get_saved_movies(status=None, sort="title"):
    """List saved movies with their rating (if any), filtered and sorted."""
    order_by = SORT_OPTIONS.get(sort, SORT_OPTIONS["title"])
    sql = ("SELECT m.*, r.stars, r.review FROM movies m "
           "LEFT JOIN ratings r ON r.tmdb_id = m.tmdb_id ")
    params = ()
    if status in VALID_STATUSES:
        sql += "WHERE m.status = ? "
        params = (status,)
    sql += "ORDER BY " + order_by
    with connection() as conn:
        return _rows(conn.execute(sql, params))


def get_saved_movie(tmdb_id):
    """Return one saved movie (with rating) as a dict, or None if not saved."""
    with connection() as conn:
        row = conn.execute(
            "SELECT m.*, r.stars, r.review FROM movies m "
            "LEFT JOIN ratings r ON r.tmdb_id = m.tmdb_id WHERE m.tmdb_id = ?",
            (tmdb_id,),
        ).fetchone()
    return dict(row) if row else None


def check_stars(stars):
    """Return stars as a whole number from 1 to 5. Raises ValueError for anything else."""
    try:
        stars = int(stars)
    except (TypeError, ValueError):
        raise ValueError("Stars must be a whole number from 1 to 5.")
    if not 1 <= stars <= 5:
        raise ValueError("Stars must be from 1 to 5.")
    return stars


def set_rating(tmdb_id, stars, review):
    """Store a 1 to 5 star rating. Raises ValueError for anything else."""
    stars = check_stars(stars)
    with connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ratings (tmdb_id, stars, review) VALUES (?, ?, ?)",
            (tmdb_id, stars, (review or "").strip()),
        )


def delete_movie(tmdb_id):
    """Remove a movie. Its rating goes too (ON DELETE CASCADE)."""
    with connection() as conn:
        conn.execute("DELETE FROM movies WHERE tmdb_id = ?", (tmdb_id,))


def stats_summary():
    """Headline numbers: how many saved, watched, rated, and the average stars."""
    with connection() as conn:
        row = conn.execute(
            "SELECT COUNT(m.tmdb_id) AS count, "
            "SUM(CASE WHEN m.status = 'watched' THEN 1 ELSE 0 END) AS watched, "
            "COUNT(r.stars) AS rated, ROUND(AVG(r.stars), 1) AS average "
            "FROM movies m LEFT JOIN ratings r ON r.tmdb_id = m.tmdb_id"
        ).fetchone()
    return dict(row)


def stats_by_year():
    """How many movies were saved from each release year."""
    with connection() as conn:
        return _rows(conn.execute(
            "SELECT m.year, COUNT(*) AS count, ROUND(AVG(r.stars), 1) AS average "
            "FROM movies m LEFT JOIN ratings r ON r.tmdb_id = m.tmdb_id "
            "GROUP BY m.year ORDER BY m.year DESC"
        ))


def top_rated(limit=5):
    """The highest rated movies, best first."""
    with connection() as conn:
        return _rows(conn.execute(
            "SELECT m.tmdb_id, m.title, m.year, m.poster_url, r.stars, r.review "
            "FROM movies m JOIN ratings r ON r.tmdb_id = m.tmdb_id "
            "ORDER BY r.stars DESC, r.rated_at DESC LIMIT ?",
            (limit,),
        ))


def set_status(tmdb_id, status):
    """Mark a movie as 'watchlist' or 'watched'. Raises ValueError otherwise."""
    if status not in VALID_STATUSES:
        raise ValueError("Status must be 'watchlist' or 'watched'.")
    with connection() as conn:
        conn.execute("UPDATE movies SET status = ? WHERE tmdb_id = ?", (status, tmdb_id))


def save_genres(tmdb_id, genres):
    """Record the genres for a movie. genres is a list of {id, name}."""
    with connection() as conn:
        for genre in genres:
            conn.execute("INSERT OR IGNORE INTO genres (id, name) VALUES (?, ?)",
                         (genre["id"], genre["name"]))
            conn.execute("INSERT OR IGNORE INTO movie_genres (tmdb_id, genre_id) "
                         "VALUES (?, ?)", (tmdb_id, genre["id"]))


def stats_by_genre():
    """Count of saved movies per genre. Joins three tables."""
    with connection() as conn:
        return _rows(conn.execute(
            "SELECT g.name, COUNT(*) AS count FROM genres g "
            "JOIN movie_genres mg ON mg.genre_id = g.id "
            "JOIN movies m ON m.tmdb_id = mg.tmdb_id "
            "GROUP BY g.name ORDER BY count DESC, g.name"
        ))


def get_rated_movies():
    """Movies that have a rating: the input for the recommender."""
    with connection() as conn:
        return _rows(conn.execute(
            "SELECT m.title, m.year, r.stars, r.review FROM movies m "
            "JOIN ratings r ON r.tmdb_id = m.tmdb_id ORDER BY r.stars DESC"
        ))


def cache_recommendations(rows):
    """Replace the stored recommendations with a fresh set.

    Each row is a dict with title, reason, tmdb_id, poster_url. We keep a
    copy so the Recommend page loads instantly and does not cost an
    OpenAI call every visit.
    """
    with connection() as conn:
        conn.execute("DELETE FROM recommendations")
        conn.executemany(
            "INSERT INTO recommendations (title, reason, tmdb_id, poster_url) "
            "VALUES (?, ?, ?, ?)",
            [(r["title"], r.get("reason", ""), r.get("tmdb_id"), r.get("poster_url"))
             for r in rows],
        )


def get_cached_recommendations():
    """Return the last saved recommendations (may be an empty list)."""
    with connection() as conn:
        return _rows(conn.execute("SELECT * FROM recommendations ORDER BY id"))


def get_movie_genres(tmdb_id):
    """The genres stored for one saved movie, A to Z."""
    with connection() as conn:
        return _rows(conn.execute(
            "SELECT g.id, g.name FROM genres g "
            "JOIN movie_genres mg ON mg.genre_id = g.id "
            "WHERE mg.tmdb_id = ? ORDER BY g.name",
            (tmdb_id,),
        ))


def ticket_balance(earn):
    """Tickets earned from saving, rating and watching films, minus tickets spent on crates."""
    with connection() as conn:
        return conn.execute(
            "SELECT ? + ? * (SELECT COUNT(*) FROM movies) "
            "+ ? * (SELECT COUNT(*) FROM ratings) "
            "+ ? * (SELECT COUNT(*) FROM movies WHERE status = 'watched') "
            "- (SELECT COALESCE(SUM(cost), 0) FROM crate_openings)",
            (earn["start"], earn["save"], earn["rating"], earn["watched"]),
        ).fetchone()[0]


def record_opening(movie, rarity, cost):
    """Store a crate opening and return its id."""
    with connection() as conn:
        cursor = conn.execute(
            "INSERT INTO crate_openings (tmdb_id, title, year, poster_url, rarity, cost) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (movie["tmdb_id"], movie["title"], movie.get("year", ""),
             movie.get("poster_url"), rarity, cost),
        )
        return cursor.lastrowid


def get_opening(opening_id):
    """One crate opening as a dict, or None."""
    with connection() as conn:
        row = conn.execute("SELECT * FROM crate_openings WHERE id = ?", (opening_id,)).fetchone()
    return dict(row) if row else None


def get_collection():
    """Every film won from crates, one card per film and rarity, rarest first."""
    with connection() as conn:
        return _rows(conn.execute(
            "SELECT tmdb_id, title, year, poster_url, rarity, COUNT(*) AS copies "
            "FROM crate_openings GROUP BY tmdb_id, rarity "
            "ORDER BY CASE rarity WHEN 'legendary' THEN 0 WHEN 'epic' THEN 1 "
            "WHEN 'rare' THEN 2 ELSE 3 END, title COLLATE NOCASE"
        ))


def random_watchlist_movie():
    """A random film from the watchlist, or None if it is empty."""
    with connection() as conn:
        row = conn.execute(
            "SELECT * FROM movies WHERE status = 'watchlist' ORDER BY RANDOM() LIMIT 1"
        ).fetchone()
    return dict(row) if row else None
