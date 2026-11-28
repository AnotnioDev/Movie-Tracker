# Project interfaces

These contracts connect the Week 1 and Week 2 materials. A later lesson may
extend one deliberately, but must update its callers and tests together.

| Interface | Contract |
| --- | --- |
| `main.app` | FastAPI application; lifespan initialises the local database. |
| `render(request, name, status_code=200, **context)` | HTML template response using the documented keyword interface. Adds the mode for shared navigation/credits. |
| `base.html` | Provides `title` and `content` blocks. Child templates extend it. |
| `tmdb.search_movies(query)` | P2 student function: list of five-key summary dictionaries. Blank input skips `_get`. No match returns `[]`. Expected failure raises `TmdbError`. |
| Summary dictionary | `tmdb_id` integer; `title`, `year`, `overview` strings; `poster_url` trusted complete URL or `None`. |
| `tmdb.get_movie(tmdb_id)` | Summary dictionary plus `genres` list of `{id, name}` and `runtime` integer or `None`. |
| `tmdb.get_genres()` | List of `{id, name}` dictionaries. |
| `TmdbError(message, status=None)` | Expected service/configuration/data error, with a writable `status`. It does not choose the local HTTP response status. |
| `db.connection()` | Context manager: transaction handling and guaranteed connection closure. Use for new queries. |
| `db.get_connection()` | Raw SQLite connection with named rows and foreign keys enabled. Caller owns closure. |
| `recommend.get_recommendations(rated_movies)` | Future extension only. Not implemented or called by the starter. |

## P3 handover

Replace the existing `/search` function, rather than adding another route for
the same method and path. The Week 2 implementation supplies `query`, `results`
and `error`, and uses the existing imports and renderer. It need not pass
`search_pending`; the template's optional scaffold flag is false when absent.
Follow the Week 2 template task as written, retaining the shared base blocks.
Search uses the booklet's recoverable HTML form response convention.

## P4 handover

Add `/movie/{tmdb_id}` with the typed integer parameter and the booklet's
templates. A missing record maps to 404, expected service failure to 503,
and FastAPI's default integer-validation failure to 422. Add the friendly
unmatched-path handler in the booklet. Controlled helper outcomes, rather
than guessed live identifiers, should drive missing-record tests.

## Data modes

Demo mode serves three records from `fixtures/tmdb_demo.json`, through the
same helper interfaces. Search is a case-insensitive title substring match
over that small sample. This approximates the interface, not TMDB's entire
search algorithm, ranking, pagination or failure behaviour.

Live mode uses HTTPS, credentials, the Requests connect/read timeout and
response validation. Expected failures have no raw URLs or response bodies
in their public messages. Test doubles supply controlled service outcomes.
No mode automatically persists a catalogue result in SQLite.
