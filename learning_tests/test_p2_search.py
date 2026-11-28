"""P2 acceptance tests. Run explicitly, then keep them as regression tests.

python -m pytest learning_tests/test_p2_search.py
Do not change expected values just to obtain a pass.
"""
import pytest
import tmdb

@pytest.mark.parametrize("query", ["", "   ", "\t\n"])
def test_blank_search_avoids_helper(monkeypatch, query):
    def unexpected(*args, **kwargs):
        raise AssertionError("Blank searches must not call _get")
    monkeypatch.setattr(tmdb, "_get", unexpected)
    assert tmdb.search_movies(query) == []

def test_search_trims_query_and_maps_fields(monkeypatch):
    calls = []
    def fake(path, **params):
        calls.append((path, params))
        return {"results": [{"id": 348, "title": "Alien",
                "release_date": "1979-05-25", "overview": "Teaching sample",
                "poster_path": "/sample.jpg"}]}
    monkeypatch.setattr(tmdb, "_get", fake)
    assert tmdb.search_movies("  alien  ") == [{
        "tmdb_id": 348, "title": "Alien", "year": "1979",
        "overview": "Teaching sample",
        "poster_url": "https://image.tmdb.org/t/p/w342/sample.jpg",
    }]
    assert calls == [("/search/movie", {"query": "alien", "include_adult": False})]

def test_absent_optional_values(monkeypatch):
    monkeypatch.setattr(tmdb, "_get", lambda *a, **k: {"results": [
        {"id": 99, "title": "Example", "release_date": None,
         "overview": None, "poster_path": None}]})
    item = tmdb.search_movies("example")[0]
    assert item == {"tmdb_id": 99, "title": "Example", "year": "",
                    "overview": "", "poster_url": None}

def test_successful_empty_result(monkeypatch):
    monkeypatch.setattr(tmdb, "_get", lambda *a, **k: {"results": []})
    assert tmdb.search_movies("no match") == []

def test_service_failure_is_not_an_empty_result(monkeypatch):
    def fail(*args, **kwargs):
        raise tmdb.TmdbError("Controlled outage", 503)
    monkeypatch.setattr(tmdb, "_get", fail)
    with pytest.raises(tmdb.TmdbError) as exc:
        tmdb.search_movies("alien")
    assert exc.value.status == 503

def test_demo_results_use_same_contract():
    results = tmdb.search_movies("alien")
    assert [m["tmdb_id"] for m in results] == [348, 679]
    assert all(m["poster_url"] is None for m in results)
