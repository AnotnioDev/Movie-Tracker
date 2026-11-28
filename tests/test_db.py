import db

ALIEN = {"tmdb_id": 348, "title": "Alien", "year": "1979",
         "overview": "Something is on board.", "poster_url": None}


def test_save_twice_does_not_duplicate():
    db.init_db()
    db.save_movie(ALIEN)
    db.save_movie(ALIEN)
    assert len(db.get_saved_movies()) == 1
