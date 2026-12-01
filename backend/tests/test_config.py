from app.core.config import Settings


def test_dhan_environment_names_are_supported(monkeypatch):
    monkeypatch.setenv("DHAN_CLIENT_ID", "1100000001")
    monkeypatch.setenv("DHAN_API_BASE_URL", "https://api.dhan.co/v2")
    monkeypatch.setenv("DHAN_TIMEOUT_SECONDS", "12")
    settings = Settings(_env_file=None)
    assert settings.dhan_client_id == "1100000001"
    assert settings.dhan_api_base_url == "https://api.dhan.co/v2"
    assert settings.dhan_timeout_seconds == 12.0
