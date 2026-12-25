from fastapi import FastAPI

app = FastAPI(
    title="Business Opportunity Engine API",
    description="API سامانه فرصت‌یابی تجاری و فروش خدمات دیجیتال",
    version="0.1.0",
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "business-opportunity-engine"}


@app.get("/api/v1", tags=["system"])
def api_root() -> dict[str, str]:
    return {"name": "Business Opportunity Engine", "api_version": "v1"}
