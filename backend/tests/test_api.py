from app.main import create_app
from fastapi.testclient import TestClient


def test_local_dashboard_and_job_validation(tmp_path):
    app = create_app(data_dir=tmp_path, start_worker=False)
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        assert client.get("/").status_code == 200
        assert client.get("/readyz").json()["status"] == "ready"
        assert client.get("/api/v1/dashboard").json()["ads"] == 0
        bad = client.post("/api/v1/jobs/divar-fetch", json={"url": "https://example.com/v/123"})
        assert bad.status_code == 422
        good = client.post("/api/v1/jobs/divar-fetch", json={"url": "https://divar.ir/v/123"})
        assert good.status_code == 202
        assert good.json()["job"]["status"] == "queued"
        assert client.get("/api/v1/jobs").json()["items"][0]["job_type"] == "divar.fetch_ad"


def test_rejects_foreign_host_and_origin(tmp_path):
    app = create_app(data_dir=tmp_path, start_worker=False)
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        assert client.get("/health", headers={"host": "attacker.example"}).status_code == 400
        assert client.post(
            "/api/v1/jobs/divar-fetch",
            headers={"origin": "https://attacker.example"},
            json={"url": "https://divar.ir/v/123"},
        ).status_code == 403
        assert client.post(
            "/api/v1/jobs/divar-fetch",
            headers={"origin": "http://localhost:9999"},
            json={"url": "https://divar.ir/v/123"},
        ).status_code == 403
        assert client.post(
            "/api/v1/jobs/divar-fetch",
            headers={"origin": "http://127.0.0.1:8000"},
            json={"url": "https://divar.ir/v/123"},
        ).status_code == 202
