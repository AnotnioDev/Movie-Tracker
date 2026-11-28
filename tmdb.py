"""TMDb service boundary. P2 implements search_movies; other helpers are supplied.

Demo mode reads a small local fixture. Live mode contacts TMDb over HTTPS.
Both modes expose the same data contract. Error messages contain no keys,
tokens, response bodies or request URLs. Routes choose their own user messages.
"""
import copy
import json
import os
import re
import requests
from settings import BASE_DIR, data_mode

BASE = "https://api.themoviedb.org/3"
IMG = "https://image.tmdb.org/t/p/"

class TmdbError(Exception):
    """Expected service/configuration/data failure; status may be None."""
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status

def poster_url(path, size="w342"):
    """Return an image URL on the fixed TMDb host, or None for no poster."""
    if path in (None, ""):
        return None
    if not isinstance(path, str) or not re.fullmatch(r"/[A-Za-z0-9_.-]+", path):
        raise TmdbError("Movie data contains an invalid poster path.")
    if size not in {"w92", "w154", "w185", "w342", "w500", "w780", "original"}:
        raise ValueError("Unsupported poster size.")
    return IMG + size + path

def _year(release_date):
    """Return four initial year digits, or an empty string if unavailable."""
    if not isinstance(release_date, str):
        return ""
    return release_date[:4] if re.match(r"^[0-9]{4}(?:-|$)", release_date) else ""

def _validate_movie(item, detail=False):
    if not isinstance(item, dict):
        raise TmdbError("Movie data must contain objects.")
    if type(item.get("id")) is not int or item["id"] <= 0:
        raise TmdbError("Movie data has an invalid identifier.")
    if not isinstance(item.get("title"), str):
        raise TmdbError("Movie data has an invalid title.")
    for field in ("release_date", "overview", "poster_path"):
        if item.get(field) is not None and not isinstance(item[field], str):
            raise TmdbError("Movie data has an invalid text field.")
    poster_url(item.get("poster_path"))
    if detail:
        _validate_genres(item.get("genres", []))
        runtime = item.get("runtime")
        if runtime is not None and (type(runtime) is not int or runtime < 0):
            raise TmdbError("Movie data has an invalid runtime.")

def _validate_genres(genres):
    if not isinstance(genres, list):
        raise TmdbError("Genre data must contain a list.")
    for genre in genres:
        if (not isinstance(genre, dict) or type(genre.get("id")) is not int
                or not isinstance(genre.get("name"), str)):
            raise TmdbError("Genre data contains an invalid entry.")

def _validate_payload(path, data):
    """Validate the boundary before the teaching code uses the data."""
    if not isinstance(data, dict):
        raise TmdbError("The movie service returned an unexpected data structure.")
    if path == "/search/movie":
        if not isinstance(data.get("results"), list):
            raise TmdbError("Search data must contain a results list.")
        for item in data["results"]:
            _validate_movie(item)
    elif path == "/genre/movie/list":
        _validate_genres(data.get("genres"))
    elif re.fullmatch(r"/movie/[0-9]+", path):
        _validate_movie(data, detail=True)
    else:
        raise TmdbError("This helper does not support that endpoint.")
    return data

def _demo_get(path, params):
    """Local teaching data, not evidence that a live API credential works."""
    try:
        movies = json.loads((BASE_DIR / "fixtures/tmdb_demo.json").read_text(
            encoding="utf-8"))["movies"]
    except (OSError, ValueError, KeyError) as exc:
        raise TmdbError("The local demo fixture could not be read.") from None
    if path == "/search/movie":
        query = str(params.get("query", "")).strip().casefold()
        found = [m for m in movies if query and query in m["title"].casefold()]
        return {"page": 1, "total_pages": 1 if found else 0,
                "total_results": len(found), "results": copy.deepcopy(found)}
    if path == "/genre/movie/list":
        genres = {g["id"]: g for m in movies for g in m["genres"]}
        return {"genres": copy.deepcopy(list(genres.values()))}
    if re.fullmatch(r"/movie/[0-9]+", path):
        wanted = int(path.rsplit("/", 1)[1])
        for item in movies:
            if item["id"] == wanted:
                return copy.deepcopy(item)
        raise TmdbError("The demo catalogue has no movie with that identifier.", 404)
    raise TmdbError("This helper does not support that endpoint.")

def _get(path, **params):
    """Return validated data or raise TmdbError. This does not render a page."""
    try:
        mode = data_mode()
    except ValueError as exc:
        raise TmdbError(str(exc)) from None
    if mode == "demo":
        return _validate_payload(path, _demo_get(path, params))
    if not re.fullmatch(r"/(search/movie|genre/movie/list|movie/[0-9]+)", path):
        raise TmdbError("This helper does not support that endpoint.")
    token = os.environ.get("TMDB_READ_ACCESS_TOKEN", "").strip()
    key = os.environ.get("TMDB_API_KEY", "").strip()
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    elif key:
        params["api_key"] = key  # Supported for the original class key.
    else:
        raise TmdbError("Live mode needs a TMDb credential in the local .env file.")
    try:
        response = requests.get(
            BASE + path, params=params, headers=headers,
            timeout=(5, 10), allow_redirects=False,
        )
    except requests.RequestException:
        raise TmdbError("The movie service could not be reached.") from None
    if response.status_code != 200:
        if response.status_code in (401, 403):
            message = "The movie service rejected the credential or permission."
        elif response.status_code == 404:
            message = "The movie service could not find that resource."
        elif response.status_code == 429:
            message = "The movie service is receiving too many requests. Try later."
        else:
            message = "The movie service returned an unsuccessful response."
        raise TmdbError(message, response.status_code)
    try:
        data = response.json()
    except ValueError:
        raise TmdbError("The movie service returned invalid JSON.") from None
    return _validate_payload(path, data)

def search_movies(query: str) -> list[dict]:
    """P2: return normalised movie dictionaries for a title search.

    Strip surrounding whitespace. A blank query returns [] without _get.
    Otherwise call _get('/search/movie', query=..., include_adult=False).
    Each dictionary has exactly these keys:
      tmdb_id: int; title: str; year: str; overview: str;
      poster_url: complete trusted URL or None.
    Use _year() and poster_url(). Return [] for a successful empty result.
    Let TmdbError propagate so a caller can distinguish service failure.
    _get validates the upstream structure before returning it.
    """
    if not query or not query.strip():
        return []
    data = _get("/search/movie", query=query.strip(), include_adult=False)
    movies = []
    for item in data.get("results", []):
        movies.append({
            "tmdb_id": item["id"],
            "title": item.get("title", ""),
            "year": _year(item.get("release_date")),
            "overview": item.get("overview") or "",
            "poster_url": poster_url(item.get("poster_path")),
        })
    return movies

def get_movie(tmdb_id: int) -> dict:
    """Supplied for P4. Return summary fields, genres and runtime."""
    if type(tmdb_id) is not int or tmdb_id <= 0:
        raise TmdbError("A movie identifier must be a positive integer.", 404)
    item = _get(f"/movie/{tmdb_id}")
    return {
        "tmdb_id": item["id"], "title": item["title"],
        "year": _year(item.get("release_date")),
        "overview": item.get("overview") or "",
        "poster_url": poster_url(item.get("poster_path")),
        "genres": [{"id": g["id"], "name": g["name"]}
                   for g in item.get("genres", [])],
        "runtime": item.get("runtime"),
    }

def get_genres() -> list[dict]:
    data = _get("/genre/movie/list")
    return [{"id": g["id"], "name": g["name"]} for g in data["genres"]]
