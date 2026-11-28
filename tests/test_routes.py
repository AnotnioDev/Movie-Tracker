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
