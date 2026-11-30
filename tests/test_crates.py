import random
import crates
import db
import tmdb
from tmdb import TmdbError


def test_ticket_balance_counts_activity():
    db.init_db()
    assert db.ticket_balance(crates.EARN) == 10
    db.save_movie({"tmdb_id": 348, "title": "Alien"})
    db.set_rating(348, 5, "")
    db.set_status(348, "watched")
    assert db.ticket_balance(crates.EARN) == 16


def test_roll_only_gives_films_from_the_pool():
    for seed in range(200):
        rarity, tmdb_id, title = crates.roll(random.Random(seed))
        assert (tmdb_id, title) in crates.pool()[rarity]


def test_open_crate_spends_tickets_and_adds_a_card(client, monkeypatch):
    monkeypatch.setattr(crates, "roll", lambda rng=None: ("legendary", 348, "Alien"))
    response = client.post("/crates/open", follow_redirects=False)
    assert response.status_code == 303
    page = client.get(response.headers["location"])
    assert page.status_code == 200 and "Alien" in page.text
    assert db.ticket_balance(crates.EARN) == 10 - crates.COST
    assert db.get_collection()[0]["rarity"] == "legendary"


def test_cannot_open_without_enough_tickets(client, monkeypatch):
    monkeypatch.setattr(crates, "roll", lambda rng=None: ("rare", 573, "Moon"))
    client.post("/crates/open")
    client.post("/crates/open")
    response = client.post("/crates/open")
    assert response.status_code == 400
    assert "tickets to open a crate" in response.text
    assert db.get_collection()[0]["copies"] == 2


def test_failed_crate_spends_nothing(client, monkeypatch):
    def fail(*args, **kwargs):
        raise TmdbError("The movie service could not be reached.")
    monkeypatch.setattr(tmdb, "_get", fail)
    response = client.post("/crates/open")
    assert response.status_code == 503 and "No tickets were spent" in response.text
    assert db.ticket_balance(crates.EARN) == 10


def test_pick_lands_on_a_watchlist_film(client):
    assert "watchlist is empty" in client.get("/pick").text
    client.post("/movies/348/save")
    page = client.get("/pick")
    assert page.status_code == 200 and "Alien" in page.text


def test_toast_shows_once_after_save(client):
    page = client.post("/movies/348/save")
    assert "Saved to My Movies. +1 ticket" in page.text
    assert "Saved to My Movies. +1 ticket" not in client.get("/my-movies").text
