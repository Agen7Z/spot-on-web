import pytest

pytestmark = pytest.mark.postgres


def test_checkin_recommendations_safety_and_dietary_exclusions(client, signup):
    _, headers = signup()
    day = client.get("/api/v1/cycles/current").json()["local_date"]
    path = f"/api/v1/daily-logs/{day}"
    payload = {
        "flow": "spotting",
        "notes": "Synthetic",
        "symptoms": [
            {"slug": "cramps", "severity": 3},
            {"slug": "fatigue", "severity": 5},
        ],
    }
    response = client.put(path, json=payload, headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["flow"] == "spotting"
    assert client.get("/api/v1/periods").json()["items"] == []
    care = "/api/v1/recommendations/today"
    items = client.get(care).json()["items"]
    assert {"wrapped-warmth", "dal-and-rice"} <= {item["slug"] for item in items}
    assert (
        client.patch(
            "/api/v1/users/me/preferences", headers=headers, json={"exclusions": ["lentils"]}
        ).status_code
        == 200
    )
    assert "dal-and-rice" not in {item["slug"] for item in client.get(care).json()["items"]}
    assert (
        client.put(
            path,
            headers=headers,
            json={
                **payload,
                "revision": response.json()["revision"],
                "safety_flags": ["faintness"],
            },
        ).status_code
        == 200
    )
    result = client.get(care).json()
    assert result["items"] == [] and result["safety"]["level"] == "emergency"
    assert client.put(path, json={**payload, "revision": 1}, headers=headers).status_code == 409
    _, other = signup()
    assert client.get(path).status_code == 404
    assert client.delete(path, headers=other).status_code == 404


def test_unknown_symptom_and_explicit_absence(client, signup):
    _, headers = signup()
    path = "/api/v1/daily-logs/2024-02-29"
    assert (
        client.put(
            path,
            headers=headers,
            json={
                "symptoms": [{"slug": "unknown", "severity": 1}],
            },
        ).status_code
        == 400
    )
    assert client.put(path, headers=headers, json={"no_symptoms": True}).json()["no_symptoms"]
    assert client.delete(path, headers=headers).status_code == 204
