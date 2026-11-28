from functools import lru_cache
from os import getenv
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SPOT_ON_", env_file=ROOT_ENV, extra="ignore", hide_input_in_errors=True
    )

    environment: Literal["development", "test", "classroom", "production"] = "development"
    database_url: SecretStr | None = Field(default=None, repr=False)
    app_origin: str | None = None
    secure_cookies: bool = False
    classroom_emails: str = Field(default="", repr=False)
    public_demo_enabled: bool = False
    google_client_id: str | None = None
    google_client_secret: SecretStr | None = Field(default=None, repr=False)
    oauth_session_secret: SecretStr | None = Field(default=None, repr=False)
    resend_api_key: SecretStr | None = Field(default=None, repr=False)
    mail_from: str | None = None
    frontend_dir: Path | None = None

    @property
    def local_mode(self) -> bool:
        return self.environment in {"development", "test"}

    @property
    def public_demo(self) -> bool:
        return self.environment == "classroom" and self.public_demo_enabled

    @property
    def origin(self) -> str | None:
        return self.app_origin or (
            getenv("RENDER_EXTERNAL_URL") if self.environment == "classroom" else None
        )

    @property
    def google_enabled(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret)

    @property
    def password_enabled(self) -> bool:
        return not self.public_demo and (
            self.local_mode or bool(self.resend_api_key and self.mail_from)
        )

    def permits_account(self, email: str) -> bool:
        if self.environment != "classroom" or self.public_demo:
            return True
        return email.casefold() in {
            address.strip().casefold() for address in self.classroom_emails.split(",")
        } - {""}

    @model_validator(mode="after")
    def hosted_settings(self):
        if bool(self.google_client_id) != bool(self.google_client_secret):
            raise ValueError("Set both Google client credentials.")
        if self.google_enabled and (
            not self.origin
            or not self.oauth_session_secret
            or len(self.oauth_session_secret.get_secret_value()) < 32
        ):
            raise ValueError("Google sign-in requires an origin and a strong OAuth session secret.")
        if bool(self.resend_api_key) != bool(self.mail_from):
            raise ValueError("Set both the Resend sending key and sender address.")
        if self.resend_api_key and not self.origin:
            raise ValueError("Resend requires the application origin.")
        if self.environment == "classroom":
            origin = urlsplit(self.origin or "")
            if (
                origin.scheme != "https"
                or not origin.hostname
                or origin.path
                or origin.query
                or origin.fragment
                or origin.username
                or not self.database_url
            ):
                raise ValueError("Hosted demo modes require an HTTPS origin and PostgreSQL.")
        if (
            self.environment == "classroom"
            and not self.public_demo
            and not self.classroom_emails.strip(" ,")
        ):
            raise ValueError("Classroom mode requires invited emails.")
        if self.public_demo and not self.google_enabled:
            raise ValueError("The public demo requires Google sign-in.")
        return self

    @field_validator("database_url")
    @classmethod
    def require_postgres(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None
        try:
            url = make_url(value.get_secret_value())
        except ArgumentError:
            raise ValueError("Expected a PostgreSQL URL using postgresql+psycopg.") from None
        if url.drivername not in {"postgresql", "postgresql+psycopg"} or not url.database:
            raise ValueError("Expected a PostgreSQL URL using postgresql+psycopg.")
        if url.drivername == "postgresql":
            normalized = url.set(drivername="postgresql+psycopg")
            return SecretStr(normalized.render_as_string(hide_password=False))
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
