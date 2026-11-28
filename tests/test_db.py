import pytest
import db

ALIEN = {"tmdb_id": 348, "title": "Alien", "year": "1979",
         "overview": "Something is on board.", "poster_url": None}


def test_save_twice_does_not_duplicate():
    db.init_db()
    db.save_movie(ALIEN)
    db.save_movie(ALIEN)
    assert len(db.get_saved_movies()) == 1


def test_rating_validation():
    db.init_db()
    db.save_movie(ALIEN)
    for bad in (0, 6, 7, "abc", None):
        with pytest.raises(ValueError):
            db.set_rating(348, bad, "")
    db.set_rating(348, "4", "Good")
    assert db.get_saved_movie(348)["stars"] == 4
