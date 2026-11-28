from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SPOT_ON_", env_file=ROOT_ENV, extra="ignore", hide_input_in_errors=True
    )

    environment: Literal["development", "test", "production"] = "development"
    database_url: SecretStr | None = Field(default=None, repr=False)
    app_origin: str | None = None
    secure_cookies: bool = False

    @field_validator("database_url")
    @classmethod
    def require_postgres(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None
        try:
            url = make_url(value.get_secret_value())
        except ArgumentError:
            raise ValueError("Expected a PostgreSQL URL using postgresql+psycopg.") from None
        if url.drivername != "postgresql+psycopg" or not url.database:
            raise ValueError("Expected a PostgreSQL URL using postgresql+psycopg.")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
