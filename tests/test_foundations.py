"""Checks for supplied infrastructure. These pass before the P2 exercise."""
import json
import sqlite3
import pytest
import requests
import db
import tmdb
import tmdb_check
from settings import BASE_DIR, database_path

def test_home_and_assets(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Movie Tracker" in response.text
    assert 'lang="en-AU"' in response.text
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/about").status_code == 200

def test_blank_search_has_form(client):
    response = client.get("/search")
    assert response.status_code == 200
    assert 'name="q"' in response.text

def test_html_values_are_escaped(client):
    response = client.get("/search", params={"q": '<script>alert("x")</script>'})
    assert "<script>" not in response.text
    assert "&lt;script&gt;" in response.text

def test_relative_database_path_uses_project(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_PATH", "tracker.db")
    monkeypatch.chdir(tmp_path)
    assert database_path() == BASE_DIR / "tracker.db"

def test_init_preserves_existing_data():
    db.init_db()
    with db.connection() as conn:
        conn.execute("INSERT INTO movies (tmdb_id, title) VALUES (?, ?)", (348, "Alien"))
    db.init_db()
    with db.connection() as conn:
        assert conn.execute("SELECT title FROM movies").fetchone()["title"] == "Alien"

@pytest.mark.parametrize("stars", [0, 6, 3.5])
def test_rating_constraint(stars):
    db.init_db()
    with db.connection() as conn:
        conn.execute("INSERT INTO movies (tmdb_id, title) VALUES (?, ?)", (348, "Alien"))
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO ratings (tmdb_id, stars) VALUES (?, ?)", (348, stars))

def test_foreign_key_and_cascade():
    db.init_db()
    with db.connection() as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO ratings (tmdb_id, stars) VALUES (?, ?)", (999, 4))
        conn.execute("INSERT INTO movies (tmdb_id, title) VALUES (?, ?)", (348, "Alien"))
        conn.execute("INSERT INTO ratings (tmdb_id, stars) VALUES (?, ?)", (348, 4))
        conn.execute("DELETE FROM movies WHERE tmdb_id = ?", (348,))
        assert conn.execute("SELECT COUNT(*) FROM ratings").fetchone()[0] == 0

def test_connection_rolls_back_and_closes():
    db.init_db()
    with pytest.raises(RuntimeError):
        with db.connection() as conn:
            conn.execute("INSERT INTO movies (tmdb_id, title) VALUES (?, ?)", (348, "Alien"))
            raise RuntimeError("Controlled failure")
    with pytest.raises(sqlite3.ProgrammingError):
        conn.execute("SELECT 1")
    with db.connection() as check:
        assert check.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 0

def test_demo_detail_and_missing_record():
    movie = tmdb.get_movie(348)
    assert movie["title"] == "Alien" and movie["runtime"] == 117
    assert movie["poster_url"] is None
    with pytest.raises(tmdb.TmdbError) as exc:
        tmdb.get_movie(999999)
    assert exc.value.status == 404

def test_demo_search_and_genres():
    assert len(tmdb._get("/search/movie", query="alien")["results"]) == 2
    assert tmdb._get("/search/movie", query="no-match")["results"] == []
    assert {27, 28, 878} == {g["id"] for g in tmdb.get_genres()}

def test_poster_and_year():
    assert tmdb.poster_url(None) is None
    assert tmdb.poster_url("/x.jpg") == "https://image.tmdb.org/t/p/w342/x.jpg"
    assert tmdb._year(None) == ""
    assert tmdb._year("1979-05-25") == "1979"
    with pytest.raises(tmdb.TmdbError):
        tmdb.poster_url('https://untrusted.example/x.jpg')

def test_check_demo_and_safe_failure(capsys, monkeypatch):
    assert tmdb_check.main([]) == 0
    assert "No network request" in capsys.readouterr().out
    assert tmdb_check.main(["--live"]) == 1
    assert "Check failed" in capsys.readouterr().out

class FakeResponse:
    def __init__(self, status, data):
        self.status_code, self.data = status, data
    def json(self):
        if isinstance(self.data, Exception):
            raise self.data
        return self.data

def live_fake(monkeypatch, status=200, data=None):
    monkeypatch.setenv("TMDB_MODE", "live")
    monkeypatch.setenv("TMDB_READ_ACCESS_TOKEN", "test-token-not-a-real-secret")
    captured = []
    def get(url, **kwargs):
        captured.append((url, kwargs))
        return FakeResponse(status, data)
    monkeypatch.setattr(tmdb.requests, "get", get)
    return captured

def test_live_request_contract(monkeypatch):
    calls = live_fake(monkeypatch, data={"results": []})
    assert tmdb._get("/search/movie", query="alien")["results"] == []
    url, options = calls[0]
    assert url == tmdb.BASE + "/search/movie"
    assert options["headers"]["Authorization"].startswith("Bearer ")
    assert "api_key" not in options["params"]
    assert options["timeout"] == (5, 10)
    assert options["allow_redirects"] is False

def test_legacy_key_supported(monkeypatch):
    calls = live_fake(monkeypatch, data={"results": []})
    monkeypatch.delenv("TMDB_READ_ACCESS_TOKEN")
    monkeypatch.setenv("TMDB_API_KEY", "dummy-key")
    tmdb._get("/search/movie", query="alien")
    assert calls[0][1]["params"]["api_key"] == "dummy-key"

@pytest.mark.parametrize("status", [301, 401, 403, 404, 429, 500])
def test_http_failure_keeps_status_without_exposing_body(monkeypatch, status):
    live_fake(monkeypatch, status, {"message": "SENSITIVE RESPONSE"})
    with pytest.raises(tmdb.TmdbError) as exc:
        tmdb._get("/search/movie", query="alien")
    assert exc.value.status == status
    assert "SENSITIVE" not in str(exc.value)
    assert "test-token" not in str(exc.value)

@pytest.mark.parametrize("payload", [ValueError("SENSITIVE"), [], {},
    {"results": {}}, {"results": [{"id": True, "title": "Invalid"}]}])
def test_bad_json_or_shape_is_service_error(monkeypatch, payload):
    live_fake(monkeypatch, data=payload)
    with pytest.raises(tmdb.TmdbError) as exc:
        tmdb._get("/search/movie", query="alien")
    assert "SENSITIVE" not in str(exc.value)

def test_timeout_is_expected_service_failure(monkeypatch):
    live_fake(monkeypatch)
    def timeout(*args, **kwargs):
        raise requests.Timeout("SENSITIVE URL")
    monkeypatch.setattr(tmdb.requests, "get", timeout)
    with pytest.raises(tmdb.TmdbError) as exc:
        tmdb._get("/search/movie", query="alien")
    assert exc.value.status is None and "SENSITIVE" not in str(exc.value)
