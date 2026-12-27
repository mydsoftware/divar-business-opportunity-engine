from __future__ import annotations
import sqlite3
from contextlib import contextmanager
from datetime import UTC,datetime
from pathlib import Path
from typing import Iterator
SCHEMA_VERSION=1
MIGRATIONS={1:"""
CREATE TABLE ads(id TEXT PRIMARY KEY,source TEXT NOT NULL CHECK(source='divar'),source_record_id TEXT NOT NULL,source_url TEXT NOT NULL,title TEXT NOT NULL,description TEXT,category_path_json TEXT NOT NULL,observed_at TEXT NOT NULL,content_fingerprint TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,UNIQUE(source,source_record_id));
CREATE INDEX idx_ads_observed_at ON ads(observed_at DESC);
CREATE INDEX idx_ads_fingerprint ON ads(content_fingerprint);
CREATE TABLE ad_history(id INTEGER PRIMARY KEY AUTOINCREMENT,ad_id TEXT NOT NULL REFERENCES ads(id) ON DELETE CASCADE,content_fingerprint TEXT NOT NULL,title TEXT NOT NULL,description TEXT,observed_at TEXT NOT NULL,recorded_at TEXT NOT NULL);
CREATE INDEX idx_ad_history_ad_id ON ad_history(ad_id,recorded_at DESC);
CREATE TABLE jobs(id TEXT PRIMARY KEY,job_type TEXT NOT NULL,payload_json TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('queued','running','succeeded','failed','cancelled')),attempts INTEGER NOT NULL DEFAULT 0,max_attempts INTEGER NOT NULL DEFAULT 3,created_at TEXT NOT NULL,scheduled_at TEXT NOT NULL,started_at TEXT,finished_at TEXT,heartbeat_at TEXT,result_json TEXT,last_error_code TEXT,last_error_message TEXT);
CREATE INDEX idx_jobs_queue ON jobs(status,scheduled_at,created_at);
CREATE INDEX idx_jobs_created ON jobs(created_at DESC);
"""}
class Database:
 def __init__(self,path:Path): self.path=Path(path)
 def connect(self)->sqlite3.Connection:
  self.path.parent.mkdir(parents=True,exist_ok=True)
  c=sqlite3.connect(self.path,timeout=10,isolation_level=None); c.row_factory=sqlite3.Row
  c.execute("PRAGMA foreign_keys=ON"); c.execute("PRAGMA busy_timeout=10000"); c.execute("PRAGMA journal_mode=WAL")
  return c
 @contextmanager
 def transaction(self,*,immediate:bool=False)->Iterator[sqlite3.Connection]:
  c=self.connect()
  try:
   c.execute("BEGIN IMMEDIATE" if immediate else "BEGIN"); yield c; c.commit()
  except Exception: c.rollback(); raise
  finally: c.close()
 def migrate(self)->None:
  with self.transaction(immediate=True) as c:
   c.execute("CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY,applied_at TEXT NOT NULL)")
   current=c.execute("SELECT COALESCE(MAX(version),0) FROM schema_migrations").fetchone()[0]
   for v in range(current+1,SCHEMA_VERSION+1):
    script=MIGRATIONS.get(v)
    if script is None: raise RuntimeError(f"Missing database migration: {v}")
    for statement in script.split(";"):
     if statement.strip(): c.execute(statement)
    c.execute("INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)",(v,datetime.now(UTC).isoformat()))
 def health(self)->bool:
  c=self.connect()
  try: return c.execute("PRAGMA quick_check").fetchone()[0]=="ok"
  finally: c.close()
