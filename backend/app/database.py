"""Minimal PostgreSQL connectivity probe for the application readiness check."""

from __future__ import annotations

import os

import psycopg


class DatabaseConfigurationError(RuntimeError):
    """Raised when the database connection string is missing or invalid."""


def _database_dsn() -> str:
    dsn = os.getenv("DATABASE_URL", "").strip()
    if not dsn:
        raise DatabaseConfigurationError("DATABASE_URL is not configured")

    # Accept the previous SQLAlchemy-style URL for backwards compatibility,
    # while using psycopg directly until the persistence layer is introduced.
    if dsn.startswith("postgresql+psycopg://"):
        dsn = "postgresql://" + dsn.removeprefix("postgresql+psycopg://")

    if not dsn.startswith(("postgresql://", "postgres://")):
        raise DatabaseConfigurationError("DATABASE_URL must use a PostgreSQL URL")

    return dsn


def check_database_connection() -> None:
    """Open a short-lived connection and verify that PostgreSQL can execute a query."""
    with psycopg.connect(_database_dsn(), connect_timeout=3) as connection:
        result = connection.execute("SELECT 1").fetchone()

    if result != (1,):
        raise psycopg.OperationalError("PostgreSQL readiness query returned an unexpected result")
