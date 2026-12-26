import asyncio

import httpx
import psycopg
from app.main import app


async def _get(path: str) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get(path)


def test_health_endpoint_returns_ok() -> None:
    response = asyncio.run(_get("/health"))
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "business-opportunity-engine",
    }


def test_readiness_endpoint_returns_ready_when_database_is_available(
    monkeypatch: object,
) -> None:
    import app.main

    monkeypatch.setattr(app.main, "check_database_connection", lambda: None)
    response = asyncio.run(_get("/health/ready"))
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "ok"}


def test_readiness_endpoint_returns_503_when_database_is_unavailable(
    monkeypatch: object,
) -> None:
    import app.main

    def unavailable() -> None:
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(app.main, "check_database_connection", unavailable)
    response = asyncio.run(_get("/health/ready"))
    assert response.status_code == 503
    assert response.json() == {"detail": "database_unavailable"}


def test_readiness_endpoint_returns_503_when_database_is_not_configured(
    monkeypatch: object,
) -> None:
    import app.main
    from app.database import DatabaseConfigurationError

    def not_configured() -> None:
        raise DatabaseConfigurationError("missing DATABASE_URL")

    monkeypatch.setattr(app.main, "check_database_connection", not_configured)
    response = asyncio.run(_get("/health/ready"))
    assert response.status_code == 503
    assert response.json() == {"detail": "database_not_configured"}


def test_api_root_is_versioned() -> None:
    response = asyncio.run(_get("/api/v1"))
    assert response.status_code == 200
    assert response.json() == {
        "name": "Business Opportunity Engine",
        "api_version": "v1",
    }
