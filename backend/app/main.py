from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlparse
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from app.config import APP_HOST, APP_PORT, DATA_DIR, WEB_DIR
from app.database import Database
from app.divar import AdapterError, validate_divar_url
from app.repository import Repository
from app.schemas import ApiVersionResponse, HealthResponse
from app.worker import LocalWorker

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


class DivarFetchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(min_length=12, max_length=2048)


def create_app(data_dir: Path | None = None, web_dir: Path | None = None, *, start_worker: bool = True) -> FastAPI:
    root = Path(data_dir) if data_dir else DATA_DIR
    static_dir = Path(web_dir) if web_dir else WEB_DIR
    db = Database(root / "engine.sqlite3")
    repo = Repository(db)
    worker = LocalWorker(repo)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        root.mkdir(parents=True, exist_ok=True)
        (root / "storage").mkdir(parents=True, exist_ok=True)
        db.migrate()
        if start_worker:
            worker.start()
        try:
            yield
        finally:
            worker.stop()

    application = FastAPI(title="MYD Business Opportunity Engine", version="0.2.0", lifespan=lifespan)
    application.state.database = db
    application.state.repository = repo
    application.state.worker = worker

    @application.middleware("http")
    async def local_host_guard(request: Request, call_next):
        host_header = request.headers.get("host", "").lower()
        host = request.url.hostname
        if host not in {"127.0.0.1", "localhost"}:
            return HTMLResponse("Invalid Host header", status_code=400)
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            origin = request.headers.get("origin")
            if origin:
                parsed = urlparse(origin)
                if (
                    parsed.scheme != "http"
                    or parsed.hostname not in {"127.0.0.1", "localhost"}
                    or parsed.netloc.lower() != host_header
                    or parsed.path
                    or parsed.query
                    or parsed.fragment
                ):
                    return HTMLResponse("Cross-origin request rejected", status_code=403)
        return await call_next(request)

    @application.get("/health", tags=["system"], response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(status="ok", service="business-opportunity-engine")

    @application.get("/readyz", tags=["system"])
    def readiness() -> dict:
        try:
            return {"status": "ready", "database": db.health()}
        except Exception as exc:
            raise HTTPException(status_code=503, detail="database_unavailable") from exc

    @application.get("/api/v1", tags=["system"], response_model=ApiVersionResponse)
    def api_root() -> ApiVersionResponse:
        return ApiVersionResponse(name="Business Opportunity Engine", api_version="v1")

    @application.get("/api/v1/dashboard")
    def dashboard() -> dict:
        return repo.counts()

    @application.get("/api/v1/ads")
    def list_ads(limit: int = 50) -> dict:
        if not 1 <= limit <= 100:
            raise HTTPException(status_code=422, detail="limit must be between 1 and 100")
        return {"items": repo.list_ads(limit), "count": repo.counts()["ads"]}

    @application.get("/api/v1/jobs")
    def list_jobs(limit: int = 20) -> dict:
        if not 1 <= limit <= 100:
            raise HTTPException(status_code=422, detail="limit must be between 1 and 100")
        return {"items": repo.list_jobs(limit)}

    @application.post("/api/v1/jobs/divar-fetch", status_code=202)
    def enqueue_divar_fetch(payload: DivarFetchRequest) -> dict:
        try:
            url = validate_divar_url(payload.url)
        except AdapterError as exc:
            raise HTTPException(status_code=422, detail={"code": exc.code, "message": str(exc)}) from exc
        return {"job": repo.enqueue("divar.fetch_ad", {"url": url})}

    @application.get("/api/v1/jobs/{job_id}")
    def get_job(job_id: UUID) -> dict:
        job = repo.get_job(str(job_id))
        if job is None:
            raise HTTPException(status_code=404, detail="job_not_found")
        return {"job": job}

    @application.delete("/api/v1/jobs/{job_id}", status_code=204)
    def cancel_job(job_id: UUID) -> None:
        if not repo.cancel_job(str(job_id)):
            raise HTTPException(status_code=409, detail="job_not_cancellable")

    @application.get("/", include_in_schema=False)
    def dashboard_page():
        index = static_dir / "index.html"
        if index.is_file():
            return FileResponse(index)
        fallback = WEB_DIR / "index.html"
        if fallback.is_file():
            return FileResponse(fallback)
        return HTMLResponse("<h1>MYD Business Opportunity Engine</h1><p>Web UI build is missing.</p>")

    if (static_dir / "_next").is_dir():
        application.mount("/", StaticFiles(directory=static_dir, html=True), name="web")
    return application


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=APP_HOST, port=APP_PORT, reload=False)
