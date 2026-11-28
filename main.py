"""Movie Tracker routes. Run: python -m uvicorn main:app --reload"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from settings import BASE_DIR, data_mode
import db
import tmdb
from tmdb import TmdbError

templates = Jinja2Templates(directory=BASE_DIR / "templates")

@asynccontextmanager
async def lifespan(app):
    data_mode()  # Fail clearly on invalid configuration.
    db.init_db()
    yield

app = FastAPI(title="Movie Tracker", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

def render(request, name, status_code=200, **context):
    """The renderer used by the Week 2 booklet and subsequent routes."""
    context.setdefault("data_mode", data_mode())
    return templates.TemplateResponse(
        request=request, name=name, context=context, status_code=status_code,
    )

@app.get("/")
def index(request: Request):
    return render(request, "index.html")

@app.get("/search")
def search(request: Request, q: str = ""):
    """P3 connects this route to the search helper completed in P2."""
    return render(
        request, "search.html", query=q.strip(), results=[], error=None,
        search_pending=True,
    )

@app.get("/about")
def about(request: Request):
    return render(request, "about.html")
