-- Initial single-user schema. Later lessons add queries and related tables.
-- CREATE IF NOT EXISTS preserves existing tables, but does not update them.
CREATE TABLE IF NOT EXISTS movies (
    tmdb_id INTEGER PRIMARY KEY CHECK (tmdb_id > 0),
    title TEXT NOT NULL,
    year TEXT,
    overview TEXT,
    poster_url TEXT,
    status TEXT NOT NULL DEFAULT 'watchlist'
        CHECK (status IN ('watchlist', 'watched')),
    saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS ratings (
    tmdb_id INTEGER PRIMARY KEY REFERENCES movies(tmdb_id) ON DELETE CASCADE,
    stars INTEGER NOT NULL
        CHECK (typeof(stars) = 'integer' AND stars BETWEEN 1 AND 5),
    review TEXT,
    rated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS genres (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS movie_genres (
    tmdb_id INTEGER REFERENCES movies(tmdb_id) ON DELETE CASCADE,
    genre_id INTEGER REFERENCES genres(id),
    PRIMARY KEY (tmdb_id, genre_id)
);
CREATE TABLE IF NOT EXISTS recommendations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,
    reason     TEXT,
    tmdb_id    INTEGER,
    poster_url TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS crate_openings (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    tmdb_id    INTEGER NOT NULL,
    title      TEXT NOT NULL,
    year       TEXT,
    poster_url TEXT,
    rarity     TEXT NOT NULL CHECK (rarity IN ('common', 'rare', 'epic', 'legendary')),
    cost       INTEGER NOT NULL CHECK (cost >= 0),
    opened_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
