from fastapi.testclient import TestClient

from app.main import app


def test_punch_routes_require_internal_token():
    client = TestClient(app)

    response = client.get("/api/v1/punch/today", params={"discord_id": "42"})

    assert response.status_code == 401


def test_health_does_not_require_internal_token():
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
