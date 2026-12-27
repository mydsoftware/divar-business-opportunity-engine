from __future__ import annotations

import logging
import threading
import time

from app.config import JOB_LEASE_SECONDS
from app.divar import AdapterError, fetch_divar_ad
from app.repository import Repository

logger = logging.getLogger(__name__)
MIN_DIVAR_INTERVAL_SECONDS = 5.0


class LocalWorker:
    def __init__(self, repository: Repository, poll_seconds: float = 0.75):
        self.repository = repository
        self.poll_seconds = poll_seconds
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="myd-local-worker", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 15) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=timeout)

    def _run(self) -> None:
        last_divar_request = 0.0
        while not self._stop.is_set():
            try:
                job = self.repository.claim_job(JOB_LEASE_SECONDS)
                if job is None:
                    self._stop.wait(self.poll_seconds)
                    continue
                if job["job_type"] == "divar.fetch_ad":
                    delay = MIN_DIVAR_INTERVAL_SECONDS - (time.monotonic() - last_divar_request)
                    if delay > 0 and self._stop.wait(delay):
                        self.repository.fail_job(job["id"], "WORKER_SHUTDOWN", "Worker هنگام توقف عملیات را آغاز نکرد.")
                        break
                    last_divar_request = time.monotonic()
                self._process(job)
            except Exception:
                logger.exception("Worker loop error")
                self._stop.wait(self.poll_seconds)

    def _process(self, job: dict) -> None:
        job_id = job["id"]
        try:
            if job["job_type"] != "divar.fetch_ad":
                raise AdapterError("UNKNOWN_JOB_TYPE", "نوع عملیات پشتیبانی نمی‌شود.")
            ad = fetch_divar_ad(job["payload"]["url"])
            stored, created = self.repository.upsert_ad(ad)
            self.repository.finish_job(job_id, {
                "ad_id": stored["id"], "created": created,
                "source_record_id": stored["source_record_id"],
            })
        except AdapterError as exc:
            self.repository.fail_job(job_id, exc.code, str(exc))
        except Exception:
            logger.exception("Job failed: %s", job_id)
            self.repository.fail_job(job_id, "INTERNAL_ERROR", "اجرای عملیات با خطای داخلی مواجه شد.")
