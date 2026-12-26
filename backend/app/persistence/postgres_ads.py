"""PostgreSQL storage for current ad state and immutable content versions."""
from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, Protocol
from uuid import UUID

from app.divar_adapter import NormalizedAd


class Cursor(Protocol):
    def execute(self, query: str, params: tuple[Any, ...] | None = None) -> Any: ...
    def fetchone(self) -> tuple[Any, ...] | None: ...
    def close(self) -> None: ...


class Connection(Protocol):
    def cursor(self) -> Cursor: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
    def close(self) -> None: ...


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS ads (
 id UUID PRIMARY KEY, source VARCHAR(32) NOT NULL, source_record_id VARCHAR(160) NOT NULL,
 source_url TEXT NOT NULL, title VARCHAR(300) NOT NULL, description TEXT,
 category_path JSONB NOT NULL, location JSONB, observed_at TIMESTAMPTZ NOT NULL,
 collected_at TIMESTAMPTZ NOT NULL, content_fingerprint CHAR(64) NOT NULL,
 first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CONSTRAINT uq_ads_source_record UNIQUE(source, source_record_id)
);
CREATE INDEX IF NOT EXISTS ix_ads_observed_at ON ads(observed_at DESC);
CREATE TABLE IF NOT EXISTS ad_versions (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 ad_id UUID NOT NULL REFERENCES ads(id) ON DELETE CASCADE,
 version_number INTEGER NOT NULL CHECK(version_number > 0),
 content_fingerprint CHAR(64) NOT NULL, snapshot JSONB NOT NULL,
 observed_at TIMESTAMPTZ NOT NULL, collected_at TIMESTAMPTZ NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CONSTRAINT uq_ad_versions_fingerprint UNIQUE(ad_id, content_fingerprint),
 CONSTRAINT uq_ad_versions_number UNIQUE(ad_id, version_number)
);
CREATE INDEX IF NOT EXISTS ix_ad_versions_ad_created ON ad_versions(ad_id, created_at DESC);
"""


class PostgresAdRepository:
    def __init__(self, connection_factory: Callable[[], Connection]) -> None:
        self.connect = connection_factory

    def initialize(self) -> None:
        connection, cursor = self.connect(), None
        try:
            cursor = connection.cursor()
            for statement in SCHEMA_SQL.split(";"):
                if statement.strip():
                    cursor.execute(statement)
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            connection.close()

    def save(self, ad: NormalizedAd) -> tuple[UUID, bool, bool]:
        """Return (ad_id, created, content_changed); unchanged observations add no version."""
        connection, cursor = self.connect(), None
        created = changed = False
        try:
            cursor = connection.cursor()
            cursor.execute("""INSERT INTO ads
                (id,source,source_record_id,source_url,title,description,category_path,location,
                 observed_at,collected_at,content_fingerprint)
                VALUES (%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s,%s,%s)
                ON CONFLICT(source,source_record_id) DO NOTHING RETURNING id""",
                (ad.id, ad.source, ad.source_record_id, str(ad.source_url), ad.title,
                 ad.description, json.dumps(ad.category_path, ensure_ascii=False),
                 json.dumps(ad.location, ensure_ascii=False) if ad.location else None,
                 ad.observed_at, ad.collected_at, ad.content_fingerprint))
            row = cursor.fetchone()
            if row:
                ad_id, created, changed = row[0], True, True
            else:
                cursor.execute("""SELECT id,content_fingerprint FROM ads
                    WHERE source=%s AND source_record_id=%s FOR UPDATE""",
                    (ad.source, ad.source_record_id))
                existing = cursor.fetchone()
                if not existing:
                    raise RuntimeError("رکورد آگهی پس از upsert قابل بازیابی نیست")
                ad_id, old_fingerprint = existing
                changed = old_fingerprint.strip() != ad.content_fingerprint
                if changed:
                    cursor.execute("""UPDATE ads SET source_url=%s,title=%s,description=%s,
                        category_path=%s::jsonb,location=%s::jsonb,observed_at=%s,collected_at=%s,
                        content_fingerprint=%s,updated_at=NOW(),last_seen_at=NOW() WHERE id=%s""",
                        (str(ad.source_url), ad.title, ad.description,
                         json.dumps(ad.category_path, ensure_ascii=False),
                         json.dumps(ad.location, ensure_ascii=False) if ad.location else None,
                         ad.observed_at, ad.collected_at, ad.content_fingerprint, ad_id))
                else:
                    cursor.execute("UPDATE ads SET last_seen_at=NOW() WHERE id=%s", (ad_id,))
            if changed:
                cursor.execute("""INSERT INTO ad_versions
                    (ad_id,version_number,content_fingerprint,snapshot,observed_at,collected_at)
                    SELECT %s,COALESCE(MAX(version_number),0)+1,%s,%s::jsonb,%s,%s
                    FROM ad_versions WHERE ad_id=%s""",
                    (ad_id, ad.content_fingerprint,
                     json.dumps(ad.model_dump(mode="json"), ensure_ascii=False),
                     ad.observed_at, ad.collected_at, ad_id))
            connection.commit()
            return ad_id, created, changed
        except Exception:
            connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            connection.close()


def psycopg_connection_factory(dsn: str) -> Callable[[], Connection]:
    def connect() -> Connection:
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError('نصب درایور لازم است: python -m pip install "psycopg[binary]>=3.2,<4"') from exc
        return psycopg.connect(dsn)
    return connect
