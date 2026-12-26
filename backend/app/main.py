from fastapi import FastAPI, HTTPException, status
from psycopg import Error as PsycopgError

from app.database import DatabaseConfigurationError, check_database_connection
from app.schemas import ApiVersionResponse, HealthResponse

app = FastAPI(
    title="Business Opportunity Engine API",
    description="API سامانه فرصت‌یابی تجاری و فروش خدمات دیجیتال",
    version="0.1.0",
)


@app.get("/health", tags=["system"], response_model=HealthResponse)
def health() -> HealthResponse:
    """Liveness probe; intentionally does not depend on external services."""
    return HealthResponse(status="ok", service="business-opportunity-engine")


@app.get("/health/ready", tags=["system"])
def readiness() -> dict[str, str]:
    """Readiness probe; returns 503 until the configured PostgreSQL is reachable."""
    try:
        check_database_connection()
    except DatabaseConfigurationError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="database_not_configured",
        ) from None
    except PsycopgError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="database_unavailable",
        ) from None

    return {"status": "ready", "database": "ok"}


@app.get("/api/v1", tags=["system"], response_model=ApiVersionResponse)
def api_root() -> ApiVersionResponse:
    return ApiVersionResponse(name="Business Opportunity Engine", api_version="v1")
