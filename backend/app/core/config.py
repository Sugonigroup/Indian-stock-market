from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TRADEFORGE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    vault_path: Path = Path("./.local/secrets.enc.json")
    vault_key_b64: SecretStr | None = None
    admin_api_key: SecretStr | None = None
    dhan_client_id: str | None = Field(default=None, validation_alias="DHAN_CLIENT_ID")
    dhan_api_base_url: str = Field(
        default="https://api.dhan.co/v2",
        validation_alias="DHAN_API_BASE_URL",
    )
    dhan_timeout_seconds: float = Field(
        default=10.0,
        validation_alias="DHAN_TIMEOUT_SECONDS",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
