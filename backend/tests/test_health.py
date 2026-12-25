from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "business-opportunity-engine",
    }


def test_api_root_is_versioned() -> None:
    response = client.get("/api/v1")
    assert response.status_code == 200
    assert response.json()["api_version"] == "v1"
