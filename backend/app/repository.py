from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from app.database import Database


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


class Repository:
    def __init__(self, db: Database):
        self.db = db

    def enqueue(self, job_type: str, payload: dict[str, Any], max_attempts: int = 3) -> dict:
        if len(json.dumps(payload, ensure_ascii=False)) > 32_000:
            raise ValueError("Job payload exceeds 32 KB")
        job_id, now = str(uuid4()), now_iso()
        with self.db.transaction(immediate=True) as conn:
            conn.execute(
                """INSERT INTO jobs(id,job_type,payload_json,status,attempts,max_attempts,created_at,scheduled_at)
                VALUES(?,?,?,'queued',0,?,?,?)""",
                (job_id, job_type, json.dumps(payload, ensure_ascii=False), max_attempts, now, now),
            )
        return self.get_job(job_id)

    def claim_job(self, lease_seconds: int = 180) -> dict | None:
        now = datetime.now(UTC)
        cutoff = (now - timedelta(seconds=lease_seconds)).isoformat()
        with self.db.transaction(immediate=True) as conn:
            conn.execute(
                """UPDATE jobs SET status='failed',finished_at=?,heartbeat_at=NULL,
                last_error_code='WORKER_LEASE_EXPIRED',last_error_message='Worker lease expired'
                WHERE status='running' AND heartbeat_at < ? AND attempts >= max_attempts""",
                (now.isoformat(), cutoff),
            )
            conn.execute(
                "UPDATE jobs SET status='queued',started_at=NULL,heartbeat_at=NULL WHERE status='running' AND heartbeat_at < ? AND attempts < max_attempts",
                (cutoff,),
            )
            row = conn.execute(
                "SELECT * FROM jobs WHERE status='queued' AND scheduled_at<=? ORDER BY created_at LIMIT 1",
                (now.isoformat(),),
            ).fetchone()
            if row is None:
                return None
            started = now.isoformat()
            changed = conn.execute(
                "UPDATE jobs SET status='running',attempts=attempts+1,started_at=?,heartbeat_at=? WHERE id=? AND status='queued'",
                (started, started, row["id"]),
            ).rowcount
            if changed != 1:
                return None
        return self.get_job(row["id"])

    def finish_job(self, job_id: str, result: dict[str, Any]) -> None:
        with self.db.transaction(immediate=True) as conn:
            conn.execute(
                """UPDATE jobs SET status='succeeded',result_json=?,finished_at=?,heartbeat_at=NULL,
                last_error_code=NULL,last_error_message=NULL WHERE id=? AND status='running'""",
                (json.dumps(result, ensure_ascii=False), now_iso(), job_id),
            )

    def fail_job(self, job_id: str, code: str, message: str) -> None:
        with self.db.transaction(immediate=True) as conn:
            conn.execute(
                """UPDATE jobs SET status='failed',finished_at=?,heartbeat_at=NULL,
                last_error_code=?,last_error_message=? WHERE id=? AND status='running'""",
                (now_iso(), code[:80], message[:500], job_id),
            )

    def cancel_job(self, job_id: str) -> bool:
        with self.db.transaction(immediate=True) as conn:
            changed = conn.execute(
                "UPDATE jobs SET status='cancelled',finished_at=? WHERE id=? AND status='queued'",
                (now_iso(), job_id),
            ).rowcount
        return changed == 1

    def get_job(self, job_id: str) -> dict | None:
        conn = self.db.connect()
        try:
            row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        finally:
            conn.close()
        return self._job_dict(row) if row else None

    def list_jobs(self, limit: int = 20) -> list[dict]:
        conn = self.db.connect()
        try:
            rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        finally:
            conn.close()
        return [self._job_dict(row) for row in rows]

    @staticmethod
    def _job_dict(row: sqlite3.Row) -> dict:
        item = dict(row)
        item["payload"] = json.loads(item.pop("payload_json"))
        result_json = item.pop("result_json")
        item["result"] = json.loads(result_json) if result_json else None
        return item

    def upsert_ad(self, ad: dict[str, Any]) -> tuple[dict, bool]:
        now = now_iso()
        property_json = json.dumps(ad.get("property_data") or {}, ensure_ascii=False, sort_keys=True)
        with self.db.transaction(immediate=True) as conn:
            existing = conn.execute(
                "SELECT * FROM ads WHERE source=? AND source_record_id=?",
                (ad["source"], ad["source_record_id"]),
            ).fetchone()
            if existing is None:
                ad_id, created = str(uuid4()), True
                conn.execute(
                    """INSERT INTO ads(id,source,source_record_id,source_url,title,description,
                    category_path_json,property_data_json,observed_at,content_fingerprint,created_at,updated_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (ad_id, ad["source"], ad["source_record_id"], ad["source_url"], ad["title"],
                     ad.get("description"), json.dumps(ad["category_path"], ensure_ascii=False),
                     property_json, ad["observed_at"], ad["content_fingerprint"], now, now),
                )
                conn.execute(
                    """INSERT INTO ad_history(ad_id,content_fingerprint,title,description,property_data_json,
                    observed_at,recorded_at) VALUES(?,?,?,?,?,?,?)""",
                    (ad_id, ad["content_fingerprint"], ad["title"], ad.get("description"),
                     property_json, ad["observed_at"], now),
                )
            else:
                ad_id, created = existing["id"], False
                if existing["content_fingerprint"] != ad["content_fingerprint"]:
                    conn.execute(
                        """INSERT INTO ad_history(ad_id,content_fingerprint,title,description,property_data_json,
                        observed_at,recorded_at) VALUES(?,?,?,?,?,?,?)""",
                        (ad_id, ad["content_fingerprint"], ad["title"], ad.get("description"),
                         property_json, ad["observed_at"], now),
                    )
                    conn.execute(
                        """UPDATE ads SET title=?,description=?,category_path_json=?,property_data_json=?,
                        observed_at=?,content_fingerprint=?,updated_at=? WHERE id=?""",
                        (ad["title"], ad.get("description"), json.dumps(ad["category_path"], ensure_ascii=False),
                         property_json, ad["observed_at"], ad["content_fingerprint"], now, ad_id),
                    )
        return self.get_ad(ad_id), created

    def get_ad(self, ad_id: str) -> dict | None:
        conn = self.db.connect()
        try:
            row = conn.execute("SELECT * FROM ads WHERE id=?", (ad_id,)).fetchone()
        finally:
            conn.close()
        return self._ad_dict(row) if row else None

    def list_ads(self, limit: int = 50) -> list[dict]:
        conn = self.db.connect()
        try:
            rows = conn.execute("SELECT * FROM ads ORDER BY observed_at DESC LIMIT ?", (limit,)).fetchall()
        finally:
            conn.close()
        return [self._ad_dict(row) for row in rows]

    @staticmethod
    def _ad_dict(row: sqlite3.Row) -> dict:
        item = dict(row)
        item["category_path"] = json.loads(item.pop("category_path_json"))
        item["property_data"] = json.loads(item.pop("property_data_json"))
        return item

    def counts(self) -> dict[str, int]:
        conn = self.db.connect()
        try:
            ads = conn.execute("SELECT COUNT(*) FROM ads").fetchone()[0]
            queued = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='queued'").fetchone()[0]
            running = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='running'").fetchone()[0]
            failed = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='failed'").fetchone()[0]
        finally:
            conn.close()
        return {"ads": ads, "queued_jobs": queued, "running_jobs": running, "failed_jobs": failed}
