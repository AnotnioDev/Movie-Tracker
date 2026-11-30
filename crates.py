"""Ticket crates: spend tickets earned in the app to win a random film card. No real money."""
import random
from settings import data_mode

COST = 5
EARN = {"start": 10, "save": 1, "rating": 2, "watched": 3}
ODDS = {"common": 60, "rare": 25, "epic": 12, "legendary": 3}

LIVE_POOL = {
    "legendary": [(238, "The Godfather"), (278, "The Shawshank Redemption"), (680, "Pulp Fiction"),
                  (129, "Spirited Away"), (496243, "Parasite")],
    "epic": [(155, "The Dark Knight"), (27205, "Inception"), (157336, "Interstellar"),
             (120, "The Lord of the Rings: The Fellowship of the Ring"), (11, "Star Wars"),
             (348, "Alien"), (78, "Blade Runner"), (769, "GoodFellas"), (424, "Schindler's List")],
    "rare": [(603, "The Matrix"), (550, "Fight Club"), (807, "Se7en"), (105, "Back to the Future"),
             (329, "Jurassic Park"), (76341, "Mad Max: Fury Road"), (335984, "Blade Runner 2049"),
             (324857, "Spider-Man: Into the Spider-Verse"), (372058, "Your Name."), (679, "Aliens")],
    "common": [(13, "Forrest Gump"), (862, "Toy Story"), (8587, "The Lion King"), (597, "Titanic"),
               (19995, "Avatar"), (24428, "The Avengers"), (299536, "Avengers: Infinity War"),
               (808, "Shrek"), (12, "Finding Nemo"), (9806, "The Incredibles")],
}
DEMO_POOL = {
    "legendary": [(348, "Alien")],
    "epic": [(679, "Aliens")],
    "rare": [(573, "Moon")],
    "common": [(573, "Moon"), (679, "Aliens")],
}


def pool():
    """The films a crate can contain in the current data mode, grouped by rarity."""
    return DEMO_POOL if data_mode() == "demo" else LIVE_POOL


def pool_size():
    """How many different films can be collected."""
    return len({tmdb_id for films in pool().values() for tmdb_id, _ in films})


def roll(rng=random):
    """Pick a rarity using ODDS, then a film of that rarity. Returns (rarity, tmdb_id, title)."""
    rarity = rng.choices(list(ODDS), weights=list(ODDS.values()))[0]
    tmdb_id, title = rng.choice(pool()[rarity])
    return rarity, tmdb_id, title


def reel(opening, length=34, winner_at=28):
    """The strip of cards that spins past, seeded by the opening so a reload shows the same strip."""
    rng = random.Random(opening["id"])
    cards = [roll(rng) for _ in range(length)]
    cards[winner_at] = (opening["rarity"], opening["tmdb_id"], opening["title"])
    return cards, winner_at


def pick_reel(watchlist, choice, length=30, winner_at=25):
    """A strip of watchlist films that lands on the chosen one."""
    cards = [random.choice(watchlist) for _ in range(length)]
    cards[winner_at] = choice
    return cards, winner_at
