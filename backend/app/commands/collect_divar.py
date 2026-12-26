"""Manual, bounded entry point for one Divar public-search ingestion."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
from dataclasses import asdict

from app.divar_adapter import DivarClient
from app.ingestion.divar import DivarIngestionService
from app.persistence.postgres_ads import PostgresAdRepository, psycopg_connection_factory


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Collect one public Divar search page and persist normalized ads."
    )
    parser.add_argument("--url", required=True, help="Public HTTPS Divar search URL (/s/...)")
    parser.add_argument("--min-interval", type=float, default=3.0)
    parser.add_argument("--max-requests", type=int, default=20)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise SystemExit("متغیر محیطی DATABASE_URL تنظیم نشده است.")

    repository = PostgresAdRepository(psycopg_connection_factory(dsn))
    repository.initialize()
    service = DivarIngestionService(
        client=DivarClient(
            min_interval_seconds=args.min_interval,
            max_requests=args.max_requests,
        ),
        repository=repository,
    )
    summary = asyncio.run(service.ingest(args.url))
    print(json.dumps(asdict(summary), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
