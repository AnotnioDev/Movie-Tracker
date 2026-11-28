import db
import tmdb
from tmdb import TmdbError


def test_search_shows_results(client):
    response = client.get("/search?q=alien")
    assert response.status_code == 200
    assert "Alien" in response.text
    assert 'href="/movie/348"' in response.text


def test_search_tmdb_error_is_shown_not_500(client, monkeypatch):
    def fail(*args, **kwargs):
        raise TmdbError("The movie service could not be reached.")
    monkeypatch.setattr(tmdb, "_get", fail)
    response = client.get("/search?q=alien")
    assert response.status_code == 200
    assert "could not be reached" in response.text


def test_movie_detail(client):
    response = client.get("/movie/348")
    assert response.status_code == 200
    assert "Horror" in response.text


def test_unknown_movie_404(client):
    response = client.get("/movie/999999")
    assert response.status_code == 404
    assert "not found" in response.text.lower()


def test_unknown_url_404_page(client):
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert "Page not found" in response.text


def test_movie_service_failure_503(client, monkeypatch):
    def fail(*args, **kwargs):
        raise TmdbError("The movie service could not be reached.")
    monkeypatch.setattr(tmdb, "_get", fail)
    response = client.get("/movie/348")
    assert response.status_code == 503
    assert "could not be reached" in response.text


def test_movie_id_must_be_integer(client):
    assert client.get("/movie/abc").status_code == 422


def test_save_redirects_and_stores(client):
    response = client.post("/movies/348/save", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/my-movies"
    assert db.get_saved_movie(348)["title"] == "Alien"


def test_rate_rejects_7(client):
    client.post("/movies/348/save")
    response = client.post("/movies/348/rate", data={"stars": "7", "review": ""})
    assert response.status_code == 400
    assert "1 to 5" in response.text


def test_rate_accepts_4(client):
    client.post("/movies/348/save")
    response = client.post("/movies/348/rate", data={"stars": "4", "review": "Tense"},
                           follow_redirects=False)
    assert response.status_code == 303
    assert db.get_saved_movie(348)["stars"] == 4


def test_delete_empties_list(client):
    client.post("/movies/348/save")
    client.post("/movies/348/delete")
    assert db.get_saved_movies() == []


def test_status_delete_and_my_movies(client):
    client.post("/movies/348/save")
    client.post("/movies/348/status", data={"status": "watched"})
    assert "watched" in client.get("/my-movies?status=watched&sort=year").text
    assert db.get_saved_movies(status="watchlist") == []
    client.post("/movies/348/delete")
    assert db.get_saved_movies() == []
