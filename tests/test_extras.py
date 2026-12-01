import sqlite3
import db
from settings import database_path


def test_saving_normally_stores_runtime_and_genres(client):
    client.post("/movies/348/save")
    assert db.get_saved_movie(348)["runtime"] == 117
    assert {g["name"] for g in db.get_movie_genres(348)} == {"Horror", "Science Fiction"}


def test_old_database_gets_runtime_column():
    with sqlite3.connect(database_path()) as conn:
        conn.execute("CREATE TABLE movies (tmdb_id INTEGER PRIMARY KEY, title TEXT NOT NULL, "
                     "year TEXT, overview TEXT, poster_url TEXT, "
                     "status TEXT NOT NULL DEFAULT 'watchlist', "
                     "saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        conn.execute("INSERT INTO movies (tmdb_id, title) VALUES (348, 'Alien')")
    db.init_db()
    assert db.get_saved_movie(348)["runtime"] is None
    db.save_movie({"tmdb_id": 348, "title": "Alien", "runtime": 117})
    assert db.get_saved_movie(348)["runtime"] == 117


def test_saved_movie_without_details_is_filled_in_once(client):
    db.save_movie({"tmdb_id": 348, "title": "Alien"})
    page = client.get("/movie/348").text
    assert "117 min" in page and "Horror" in page
    assert db.get_saved_movie(348)["runtime"] == 117


def test_pick_lands_on_a_watchlist_film(client):
    assert "watchlist is empty" in client.get("/pick").text
    client.post("/movies/348/save")
    page = client.get("/pick")
    assert page.status_code == 200 and "Alien" in page.text


def test_toast_shows_once_after_save(client):
    page = client.post("/movies/348/save")
    assert "Saved to My Movies." in page.text
    assert "Saved to My Movies." not in client.get("/my-movies").text


def test_hours_watched_uses_saved_runtimes(client):
    client.post("/movies/348/save")
    client.post("/movies/348/status", data={"status": "watched"})
    assert db.stats_summary()["minutes_watched"] == 117
