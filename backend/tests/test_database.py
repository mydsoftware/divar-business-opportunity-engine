from __future__ import annotations

from typing import Self

import pytest

from app import database


class FakeCursor:
    def fetchone(self) -> tuple[int]:
        return (1,)


class FakeConnection:
    def __init__(self) -> None:
        self.executed: str | None = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def execute(self, query: str) -> FakeCursor:
        self.executed = query
        return FakeCursor()


def test_database_connection_executes_readiness_query(monkeypatch: pytest.MonkeyPatch) -> None:
    connection = FakeConnection()
    received: dict[str, object] = {}

    def fake_connect(dsn: str, *, connect_timeout: int) -> FakeConnection:
        received["dsn"] = dsn
        received["connect_timeout"] = connect_timeout
        return connection

    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://app:secret@127.0.0.1:5432/business_engine",
    )
    monkeypatch.setattr(database.psycopg, "connect", fake_connect)

    database.check_database_connection()

    assert received == {
        "dsn": "postgresql://app:secret@127.0.0.1:5432/business_engine",
        "connect_timeout": 3,
    }
    assert connection.executed == "SELECT 1"


def test_database_connection_accepts_legacy_sqlalchemy_scheme(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    received: dict[str, object] = {}

    def fake_connect(dsn: str, *, connect_timeout: int) -> FakeConnection:
        received["dsn"] = dsn
        return FakeConnection()

    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://app:secret@127.0.0.1:5432/business_engine",
    )
    monkeypatch.setattr(database.psycopg, "connect", fake_connect)

    database.check_database_connection()

    assert received["dsn"] == "postgresql://app:secret@127.0.0.1:5432/business_engine"


def test_database_connection_requires_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(database.DatabaseConfigurationError, match="DATABASE_URL"):
        database.check_database_connection()


def test_database_connection_rejects_non_postgresql_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", "sqlite:///local.db")

    with pytest.raises(database.DatabaseConfigurationError, match="PostgreSQL"):
        database.check_database_connection()
