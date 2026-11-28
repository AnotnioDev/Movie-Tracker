"""Small, explicit configuration shared by the app and command-line tools."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
# Existing process variables take precedence. Never print the .env contents.
load_dotenv(BASE_DIR / ".env", override=False)

def data_mode():
    mode = os.environ.get("TMDB_MODE", "demo").strip().lower()
    if mode not in {"demo", "live"}:
        raise ValueError("TMDB_MODE must be demo or live.")
    return mode

def database_path():
    path = Path(os.environ.get("DATABASE_PATH", "tracker.db"))
    return path if path.is_absolute() else BASE_DIR / path
