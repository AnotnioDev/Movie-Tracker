import json
import db
import recommend
import tmdb
from tmdb import TmdbError


def test_search_shows_results(client):
    response = client.get("/search?q=alien")
    assert response.status_code == 200
    assert "Alien" in response.text
    assert 'href="/movie/348"' in response.text


class FakeResponse:
    def __init__(self, status):
        self.status_code = status


def test_search_tmdb_error_is_shown_not_500(client, monkeypatch):
    monkeypatch.setenv("TMDB_MODE", "live")
    monkeypatch.setenv("TMDB_API_KEY", "bad-key")
    monkeypatch.setattr(tmdb.requests, "get", lambda *args, **kwargs: FakeResponse(401))
    response = client.get("/search?q=alien")
    assert response.status_code == 200
    assert "rejected the credential" in response.text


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


def test_recommend_flow(client, monkeypatch):
    assert client.get("/recommend").status_code == 200
    response = client.post("/recommend/refresh")
    assert response.status_code == 200 and "Rate a few movies" in response.text
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-real")
    fake = [{"title": "Moon", "year": "2009", "reason": "Quiet, clever science fiction."}]
    fake += [{"title": f"Film {n}", "year": "2000", "reason": "Because."} for n in range(4)]
    monkeypatch.setattr(recommend, "_call_model", lambda prompt: json.dumps(fake))
    client.post("/movies/348/save")
    client.post("/movies/348/rate", data={"stars": "5"})
    response = client.post("/recommend/refresh", follow_redirects=False)
    assert response.status_code == 303
    page = client.get("/recommend")
    assert "Moon" in page.text and "Quiet, clever" in page.text
    assert len(db.get_cached_recommendations()) == 5


def test_rate_boundaries(client):
    client.post("/movies/348/save")
    for good in ("1", "5"):
        response = client.post("/movies/348/rate", data={"stars": good, "review": ""},
                               follow_redirects=False)
        assert response.status_code == 303
        assert db.get_saved_movie(348)["stars"] == int(good)
    for bad in ("0", "6"):
        response = client.post("/movies/348/rate", data={"stars": bad, "review": ""})
        assert response.status_code == 400
        assert "1 to 5" in response.text
    assert db.get_saved_movie(348)["stars"] == 5


def test_rate_rejects_abc_and_nothing(client):
    client.post("/movies/348/save")
    for bad in ("abc", ""):
        response = client.post("/movies/348/rate", data={"stars": bad, "review": ""})
        assert response.status_code == 400
        assert "whole number" in response.text
    assert db.get_saved_movie(348)["stars"] is None


def test_saved_movie_page_uses_database_not_tmdb(client, monkeypatch):
    client.post("/movies/348/save")
    def unexpected(*args, **kwargs):
        raise AssertionError("A saved movie's page must not call TMDb")
    monkeypatch.setattr(tmdb, "_get", unexpected)
    response = client.get("/movie/348")
    assert response.status_code == 200
    assert "Alien" in response.text and "Horror" in response.text


def test_rating_an_unsaved_movie_stores_its_genres(client):
    client.post("/movies/679/rate", data={"stars": "4"})
    assert {g["name"] for g in db.get_movie_genres(679)} == {"Action", "Science Fiction"}


def test_bad_rating_on_unsaved_movie_stores_nothing(client):
    response = client.post("/movies/679/rate", data={"stars": "7"})
    assert response.status_code == 400
    assert db.get_saved_movie(679) is None


def test_save_and_rate_unknown_movie_give_404_page(client):
    for path, data in (("/movies/999999/save", None), ("/movies/999999/rate", {"stars": "3"})):
        response = client.post(path, data=data)
        assert response.status_code == 404
        assert "Page not found" in response.text


def test_save_when_tmdb_down_gives_message(client, monkeypatch):
    def fail(*args, **kwargs):
        raise TmdbError("The movie service could not be reached.")
    monkeypatch.setattr(tmdb, "_get", fail)
    response = client.post("/movies/348/save")
    assert response.status_code == 503
    assert "could not be reached" in response.text


def test_unknown_status_gives_message_not_500(client):
    client.post("/movies/348/save")
    response = client.post("/movies/348/status", data={"status": "seen"})
    assert response.status_code == 400
    assert "watchlist" in response.text and "watched" in response.text
    assert db.get_saved_movie(348)["status"] == "watchlist"


def test_rejected_rating_on_saved_movie_keeps_genres(client):
    client.post("/movies/348/save")
    response = client.post("/movies/348/rate", data={"stars": "9"})
    assert response.status_code == 400
    assert "Horror" in response.text


def test_remove_rating_keeps_the_movie(client):
    client.post("/movies/348/rate", data={"stars": "4", "review": "Tense"})
    assert 'action="/movies/348/rating/delete"' in client.get("/movie/348").text
    response = client.post("/movies/348/rating/delete", follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/movie/348"
    movie = db.get_saved_movie(348)
    assert movie is not None and movie["stars"] is None and movie["review"] is None
    assert 'action="/movies/348/rating/delete"' not in client.get("/movie/348").text


def test_confirm_text_survives_apostrophes(client):
    db.save_movie({"tmdb_id": 424, "title": "Schindler's List"})
    page = client.get("/my-movies").text
    assert 'data-confirm="Remove Schindler&#39;s List from your list?"' in page
    assert "confirm('Remove" not in page
