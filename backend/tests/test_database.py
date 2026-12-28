from datetime import UTC, datetime, timedelta

from app.database import Database
from app.repository import Repository


def test_migration_is_idempotent(tmp_path):
    db = Database(tmp_path / "engine.sqlite3")
    db.migrate()
    db.migrate()
    conn = db.connect()
    try:
        assert conn.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0] == 2
        assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    finally:
        conn.close()


def test_job_queue_claim_and_completion(tmp_path):
    repo = Repository(Database(tmp_path / "engine.sqlite3"))
    repo.db.migrate()
    created = repo.enqueue("test.job", {"value": 7})
    claimed = repo.claim_job()
    assert claimed["id"] == created["id"]
    assert claimed["status"] == "running"
    assert claimed["attempts"] == 1
    repo.finish_job(claimed["id"], {"ok": True})
    assert repo.get_job(claimed["id"])["status"] == "succeeded"
    assert repo.get_job(claimed["id"])["result"] == {"ok": True}


def test_stale_job_is_requeued_after_process_restart(tmp_path):
    repo = Repository(Database(tmp_path / "engine.sqlite3"))
    repo.db.migrate()
    job = repo.enqueue("test.job", {})
    repo.claim_job()
    old = (datetime.now(UTC) - timedelta(minutes=10)).isoformat()
    conn = repo.db.connect()
    try:
        conn.execute("UPDATE jobs SET heartbeat_at=? WHERE id=?", (old, job["id"]))
    finally:
        conn.close()
    recovered = repo.claim_job(lease_seconds=60)
    assert recovered["id"] == job["id"]
    assert recovered["attempts"] == 2


def test_ad_upsert_is_idempotent_and_records_changes(tmp_path):
    repo = Repository(Database(tmp_path / "engine.sqlite3"))
    repo.db.migrate()
    base = {
        "source": "divar", "source_record_id": "abc123",
        "source_url": "https://divar.ir/v/abc123",
        "title": "عنوان اول", "description": "متن",
        "category_path": ["کالا"], "observed_at": "2026-12-27T10:00:00+00:00",
        "content_fingerprint": "a" * 64,
        "property_data": {"area_sqm": 100, "rooms": 2},
    }
    first, created = repo.upsert_ad(base)
    assert created is True
    second, created = repo.upsert_ad(base)
    assert created is False
    assert second["id"] == first["id"]
    assert second["property_data"] == {"area_sqm": 100, "rooms": 2}
    third, created = repo.upsert_ad({**base, "title": "عنوان دوم", "content_fingerprint": "b" * 64})
    assert created is False
    assert third["title"] == "عنوان دوم"
    conn = repo.db.connect()
    try:
        assert conn.execute("SELECT COUNT(*) FROM ad_history").fetchone()[0] == 2
        history = conn.execute("SELECT property_data_json FROM ad_history ORDER BY id DESC LIMIT 1").fetchone()[0]
        assert '"area_sqm": 100' in history
    finally:
        conn.close()


def test_cancel_only_queued_jobs(tmp_path):
    repo = Repository(Database(tmp_path / "engine.sqlite3"))
    repo.db.migrate()
    job = repo.enqueue("test.job", {})
    assert repo.cancel_job(job["id"]) is True
    assert repo.get_job(job["id"])["status"] == "cancelled"
    assert repo.cancel_job(job["id"]) is False
