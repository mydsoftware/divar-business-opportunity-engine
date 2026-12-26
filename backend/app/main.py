from fastapi import FastAPI

from app.schemas import ApiVersionResponse, HealthResponse

app = FastAPI(
    title="Business Opportunity Engine API",
    description="API سامانه فرصت‌یابی تجاری و فروش خدمات دیجیتال",
    version="0.1.0",
)


@app.get("/health", tags=["system"], response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="business-opportunity-engine")


@app.get("/api/v1", tags=["system"], response_model=ApiVersionResponse)
def api_root() -> ApiVersionResponse:
    return ApiVersionResponse(name="Business Opportunity Engine", api_version="v1")
