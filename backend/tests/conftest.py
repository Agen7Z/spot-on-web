import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import make_engine
from app.main import create_app
from app.modules.accounts.models import Mail, User

ORIGIN = "http://testserver"
PASSWORD = "Synthetic password 2026"


@pytest.fixture(scope="session")
def postgres_url():
    url = os.environ.get("SPOT_ON_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set SPOT_ON_TEST_DATABASE_URL for PostgreSQL integration tests.")
    assert make_url(url).database == "spot_on_test"
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("SPOT_ON_DATABASE_URL", url)
        get_settings.cache_clear()
        try:
            command.upgrade(Config(Path(__file__).resolve().parents[1] / "alembic.ini"), "head")
        finally:
            get_settings.cache_clear()
    return url


@pytest.fixture
def store(postgres_url):
    engine = make_engine(Settings(database_url=postgres_url, environment="test", _env_file=None))
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def client(postgres_url):
    app = create_app(Settings(database_url=postgres_url, environment="test", _env_file=None))
    with TestClient(app, headers={"Origin": ORIGIN}, client=(uuid4().hex, 50000)) as browser:
        yield browser


def mail_code(engine, email, purpose):
    with Session(engine) as db:
        return db.scalar(
            select(Mail.body)
            .join(User, Mail.user_id == User.id)
            .where(
                User.email == email,
                Mail.purpose == purpose,
            )
        )


@pytest.fixture
def signup(client, store):
    def create(*, onboarding=True):
        email = f"academic-{uuid4().hex}@example.com"
        credentials = {"email": email, "password": PASSWORD}
        assert client.post("/api/v1/auth/register", json=credentials).status_code == 202
        code = mail_code(store, email, "verify")
        response = client.post(
            "/api/v1/auth/verify-email", json={"token": code, "password": PASSWORD}
        )
        assert response.status_code == 200
        response = client.post("/api/v1/auth/login", json=credentials)
        assert response.status_code == 200
        headers = {"X-CSRF-Token": response.json()["csrf_token"]}
        if onboarding:
            response = client.patch(
                "/api/v1/users/me",
                headers=headers,
                json={
                    "timezone": "Asia/Kathmandu",
                    "adult_confirmed": True,
                    "tracking_consent": True,
                },
            )
            assert response.status_code == 200
        return credentials, headers

    return create
