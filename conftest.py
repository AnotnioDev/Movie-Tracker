"""All test suites are offline and use a temporary database by default."""
import pytest
import requests

@pytest.fixture(autouse=True)
def isolate_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("TMDB_MODE", "demo")
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    monkeypatch.delenv("TMDB_READ_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("TMDB_API_KEY", raising=False)
    def blocked(*args, **kwargs):
        raise AssertionError("Tests must replace network requests with a fake.")
    monkeypatch.setattr(requests.sessions.Session, "request", blocked)

@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    import main
    with TestClient(main.app) as test_client:
        yield test_client
