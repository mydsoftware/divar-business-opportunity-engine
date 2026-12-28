import asyncio

import httpx
from app.main import app


async def _get(path: str) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        return await client.get(path)


def test_health_endpoint_returns_ok() -> None:
    response = asyncio.run(_get("/health"))
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "business-opportunity-engine",
    }


def test_api_root_is_versioned() -> None:
    response = asyncio.run(_get("/api/v1"))
    assert response.status_code == 200
    assert response.json() == {
        "name": "Business Opportunity Engine",
        "api_version": "v1",
    }
