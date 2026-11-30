"""Movie Tracker routes. Run: python -m uvicorn main:app --reload"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from settings import BASE_DIR, data_mode
import crates
import db
import recommend
import tmdb
from tmdb import TmdbError

logging.basicConfig(filename="app.log", level=logging.WARNING,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("tracker")

templates = Jinja2Templates(directory=BASE_DIR / "templates")

TOASTS = {
    "saved": "Saved to My Movies. +1 ticket",
    "already": "Already in My Movies.",
    "saved_rated": "Saved and rated. +3 tickets",
    "rated_new": "Rating saved. +2 tickets",
    "rated": "Rating updated.",
    "watched": "Marked as watched. +3 tickets",
    "unwatched": "Moved back to your watchlist.",
    "deleted": "Removed from My Movies.",
    "recommended": "New recommendations are ready.",
}


@asynccontextmanager
async def lifespan(app):
    data_mode()  # Fail clearly on invalid configuration.
    db.init_db()
    yield

app = FastAPI(title="Movie Tracker", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


def render(request, name, status_code=200, **context):
    """Build a page from a template, adding the data mode, ticket balance and any toast."""
    toast = request.cookies.get("toast")
    context.setdefault("data_mode", data_mode())
    context.setdefault("tickets", db.ticket_balance(crates.EARN))
    context.setdefault("toast", TOASTS.get(toast))
    response = templates.TemplateResponse(
        request=request, name=name, context=context, status_code=status_code,
    )
    if toast:
        response.delete_cookie("toast")
    return response


def redirect(url, toast=None):
    """A 303 redirect after a POST, carrying a one-off toast message in a short-lived cookie."""
    response = RedirectResponse(url, status_code=303)
    if toast in TOASTS:
        response.set_cookie("toast", toast, max_age=30, httponly=True, samesite="lax")
    return response


def load_movie(tmdb_id):
    """Get a movie from our database if saved, otherwise from TMDb."""
    saved = db.get_saved_movie(tmdb_id)
    if saved:
        return dict(saved, genres=db.get_movie_genres(tmdb_id), runtime=None)
    return tmdb.get_movie(tmdb_id)


def tmdb_error_page(request, exc):
    """The page for a TMDb failure: 404 for an unknown movie, otherwise 503."""
    if exc.status == 404:
        return render(request, "404.html", status_code=404)
    return render(request, "search.html", status_code=503, query="", results=[], error=str(exc))


@app.get("/")
def index():
    """The search page is the start page."""
    return RedirectResponse("/search", status_code=307)


@app.get("/search")
def search(request: Request, q: str = ""):
    """Search TMDb. A TMDb problem is shown on the page, not as a crash."""
    results, error = [], None
    try:
        results = tmdb.search_movies(q)
    except TmdbError as exc:
        error = str(exc)
    return render(request, "search.html", query=q.strip(), results=results, error=error)


@app.get("/about")
def about(request: Request):
    """About page: data credits and how the app uses your data."""
    return render(request, "about.html", earn=crates.EARN, cost=crates.COST)


@app.get("/movie/{tmdb_id}")
def movie_detail(request: Request, tmdb_id: int):
    """Detail page for one movie. Saved movies come from the database, others from TMDb."""
    try:
        movie = load_movie(tmdb_id)
    except TmdbError as exc:
        return tmdb_error_page(request, exc)
    return render(request, "movie.html", movie=movie, saved=db.get_saved_movie(tmdb_id),
                  message=None)


@app.exception_handler(404)
def not_found(request: Request, exc):
    """Friendly page for unknown URLs."""
    return render(request, "404.html", status_code=404)


@app.get("/my-movies")
def my_movies(request: Request, status: str = "", sort: str = "title"):
    """The saved list, with optional status filter and sort order."""
    movies = db.get_saved_movies(status=status or None, sort=sort)
    return render(request, "my_movies.html", movies=movies, status=status, sort=sort)


@app.post("/movies/{tmdb_id}/save")
def save(request: Request, tmdb_id: int):
    """Save a movie (and its genres) then go to My Movies."""
    already = db.get_saved_movie(tmdb_id) is not None
    try:
        movie = tmdb.get_movie(tmdb_id)
    except TmdbError as exc:
        return tmdb_error_page(request, exc)
    db.save_movie(movie)
    db.save_genres(tmdb_id, movie["genres"])
    return redirect("/my-movies", "already" if already else "saved")


@app.post("/movies/{tmdb_id}/rate")
def rate(request: Request, tmdb_id: int, stars: str = Form(""), review: str = Form("")):
    """Rate a movie 1 to 5. Bad input re-shows the detail page with a message."""
    try:
        movie = load_movie(tmdb_id)
    except TmdbError as exc:
        return tmdb_error_page(request, exc)
    try:
        db.check_stars(stars)
        db.save_movie(movie)
        db.save_genres(tmdb_id, movie["genres"])
        db.set_rating(tmdb_id, stars, review)
    except ValueError as exc:
        return render(request, "movie.html", status_code=400, movie=movie,
                      saved=db.get_saved_movie(tmdb_id), message=str(exc))
    if movie.get("stars"):
        return redirect("/my-movies", "rated")
    return redirect("/my-movies", "rated_new" if "status" in movie else "saved_rated")


@app.post("/movies/{tmdb_id}/delete")
def delete(tmdb_id: int):
    """Remove a movie from the list."""
    db.delete_movie(tmdb_id)
    return redirect("/my-movies", "deleted")


@app.get("/stats")
def stats(request: Request):
    """Summary numbers plus three breakdown tables."""
    return render(request, "stats.html", summary=db.stats_summary(),
                  by_year=db.stats_by_year(), top=db.top_rated(),
                  by_genre=db.stats_by_genre())


@app.post("/movies/{tmdb_id}/status")
def set_status(request: Request, tmdb_id: int, status: str = Form("")):
    """Switch between watchlist and watched. Any other status re-shows the list with a message."""
    try:
        db.set_status(tmdb_id, status)
    except ValueError as exc:
        return render(request, "my_movies.html", status_code=400, movies=db.get_saved_movies(),
                      status="", sort="title", message=str(exc))
    return redirect("/my-movies", "watched" if status == "watched" else "unwatched")


@app.get("/pick")
def pick(request: Request):
    """Spin the watchlist and land on one film to watch tonight."""
    choice = db.random_watchlist_movie()
    watchlist = db.get_saved_movies(status="watchlist")
    cards, winner_at = crates.pick_reel(watchlist, choice) if choice else ([], 0)
    return render(request, "pick.html", choice=choice, cards=cards, winner_at=winner_at)


def crates_view(request, opening=None, error=None, status_code=200):
    """The crates page: balance, the last opening's reel, odds and the collection."""
    cards, winner_at = crates.reel(opening) if opening else ([], 0)
    return render(request, "crates.html", status_code=status_code, opening=opening,
                  cards=cards, winner_at=winner_at, collection=db.get_collection(),
                  cost=crates.COST, odds=crates.ODDS, earn=crates.EARN,
                  pool_size=crates.pool_size(), error=error)


@app.get("/crates")
def crates_page(request: Request, opened: int = 0):
    """Show the crates page, replaying the reel for one opening if its id is in the address."""
    return crates_view(request, opening=db.get_opening(opened) if opened else None)


@app.post("/crates/open")
def open_crate(request: Request):
    """Spend tickets on a crate: roll a film, fetch it from TMDb, record it, then show the reel."""
    if db.ticket_balance(crates.EARN) < crates.COST:
        return crates_view(request, status_code=400, error=(
            f"You need {crates.COST} tickets to open a crate. "
            "Save, rate or watch films to earn more."))
    rarity, tmdb_id, _ = crates.roll()
    try:
        movie = tmdb.get_movie(tmdb_id)
    except TmdbError as exc:
        return crates_view(request, status_code=503, error=f"{exc} No tickets were spent.")
    opening_id = db.record_opening(movie, rarity, crates.COST)
    return RedirectResponse(f"/crates?opened={opening_id}", status_code=303)


@app.get("/recommend")
def recommend_page(request: Request):
    """Show the cached recommendations (empty until Refresh is pressed)."""
    return render(request, "recommend.html", recs=db.get_cached_recommendations(),
                  error=None)


def add_poster(rec):
    """Look a recommended title up on TMDb so we can show its poster."""
    rec.setdefault("tmdb_id", None)
    rec.setdefault("poster_url", None)
    try:
        matches = tmdb.search_movies(rec["title"])
    except TmdbError:
        return rec
    if matches:
        rec["tmdb_id"] = matches[0]["tmdb_id"]
        rec["poster_url"] = matches[0]["poster_url"]
    return rec


@app.post("/recommend/refresh")
def recommend_refresh(request: Request):
    """Ask OpenAI for new recommendations and cache them."""
    rated = db.get_rated_movies()
    if not rated:
        return render(request, "recommend.html", recs=[],
                      error="Rate a few movies first so we know what you like.")
    try:
        recs = recommend.get_recommendations(rated)
    except recommend.RecommendError as exc:
        return render(request, "recommend.html", recs=db.get_cached_recommendations(),
                      error=str(exc))
    db.cache_recommendations([add_poster(rec) for rec in recs])
    return redirect("/recommend", "recommended")


@app.get("/api/movies")
def api_movies():
    """JSON version of the saved list, for other programs (and for testing)."""
    return db.get_saved_movies()


@app.exception_handler(500)
def server_error(request: Request, exc):
    """Friendly page when something in our code breaks. The detail goes to app.log."""
    log.error("500 on %s: %r", request.url.path, exc)
    return render(request, "500.html", status_code=500, tickets=None, toast=None)
