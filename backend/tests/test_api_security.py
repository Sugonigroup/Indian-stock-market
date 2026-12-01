from fastapi.testclient import TestClient

from app.main import app


def test_admin_api_is_closed_without_configured_key(monkeypatch):
    from app.core.config import get_settings

    get_settings.cache_clear()
    monkeypatch.delenv("TRADEFORGE_ADMIN_API_KEY", raising=False)
    client = TestClient(app)
    response = client.get("/api/v1/dhan/profile")
    assert response.status_code in (401, 503)
    get_settings.cache_clear()
