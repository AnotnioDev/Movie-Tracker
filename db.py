"""SQLite connection management. Add parameterised queries here from P5."""
from contextlib import contextmanager
import sqlite3
from settings import BASE_DIR, database_path

def get_connection():
    """Return an open connection. The caller must close it."""
    conn = sqlite3.connect(database_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

@contextmanager
def connection():
    """Commit on success, roll back on error, and always close."""
    conn = get_connection()
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def init_db():
    """Create missing tables. This is not a migration system."""
    with connection() as conn:
        conn.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
