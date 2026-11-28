from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from conftest import ORIGIN
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.modules.accounts.security import COOKIE

pytestmark = pytest.mark.postgres


def test_period_crud_stale_overlap_and_owner(client, signup):
    prefix = "/api/v1/periods"
    _, headers = signup()
    data = {"start_date": "2024-02-28", "end_date": "2024-03-01"}
    response = client.post(prefix, headers=headers, json=data)
    assert response.status_code == 201
    row = response.json()
    assert row["duration"] == 3
    assert client.post(prefix, headers=headers, json=data).status_code == 409
    assert (
        client.post(
            prefix,
            headers=headers,
            json={
                "start_date": (date.today() + timedelta(days=3)).isoformat(),
            },
        ).status_code
        == 400
    )
    path = f"{prefix}/{row['id']}"
    assert client.patch(path, headers=headers, json={**data, "revision": 1}).status_code == 200
    assert client.patch(path, headers=headers, json={**data, "revision": 1}).status_code == 409
    assert client.delete(path, headers={**headers, "If-Match": "1"}).status_code == 409
    _, other = signup()
    assert client.get(path).status_code == 404
    assert client.patch(path, headers=other, json={**data, "revision": 2}).status_code == 404
    assert client.delete(path, headers=other).status_code == 404


def test_open_episode_and_concurrent_submissions(client, signup, postgres_url):
    _, headers = signup()
    cookie = client.cookies[COOKIE]

    # Each TestClient gets its own application lifespan and pool.
    def isolated(start):
        with TestClient(create_app(app_settings), headers={"Origin": ORIGIN, **headers}) as browser:
            browser.cookies.set(COOKIE, cookie, path="/api")
            return browser.post("/api/v1/periods", json={"start_date": start}).status_code

    app_settings = Settings(environment="test", database_url=postgres_url, _env_file=None)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(isolated, ["2024-02-28", "2024-03-02"]))
    assert sorted(results) == [201, 409]
    rows = client.get("/api/v1/periods").json()["items"]
    assert len(rows) == 1 and rows[0]["end_date"] is None
    assert client.delete(f"/api/v1/periods/{rows[0]['id']}", headers=headers).status_code == 204
