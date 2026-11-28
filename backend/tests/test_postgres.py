import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url

from app.core.config import Settings, get_settings
from app.main import create_app


@pytest.mark.postgres
def test_migration_and_readiness_against_disposable_postgres(monkeypatch):
    test_url = os.environ.get("SPOT_ON_TEST_DATABASE_URL")
    if not test_url:
        pytest.skip("Set SPOT_ON_TEST_DATABASE_URL to run the PostgreSQL integration test.")

    assert make_url(test_url).database == "spot_on_test", "Use the dedicated test database."
    monkeypatch.setenv("SPOT_ON_DATABASE_URL", test_url)
    get_settings.cache_clear()
    config = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
    try:
        command.upgrade(config, "head")
        command.check(config)
    finally:
        get_settings.cache_clear()

    settings = Settings(_env_file=None, environment="test", database_url=test_url)
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health/ready")
        assert response.status_code == 200
        assert response.json() == {"status": "ready"}
        with client.app.state.session_factory() as session:
            revision = session.scalar(text("SELECT version_num FROM alembic_version"))
            assert revision == ScriptDirectory.from_config(config).get_current_head()
