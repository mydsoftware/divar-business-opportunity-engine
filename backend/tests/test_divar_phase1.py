import asyncio
from datetime import UTC, datetime
from pathlib import Path

import pytest
from app.divar_adapter import (
    DivarClient,
    DivarClientError,
    DivarParser,
    NormalizedAd,
    extract_ad_id,
)
from app.persistence.postgres_ads import SCHEMA_SQL, PostgresAdRepository

FIXTURES = Path(__file__).parent / "fixtures"


def test_search_parser_filters_external_and_duplicate_links():
    html = (FIXTURES / "divar_search.html").read_text(encoding="utf-8")
    ads = DivarParser().parse_search_results(html, base_url="https://divar.ir/s/tehran")
    assert len(ads) == 2
    assert {ad.source_record_id for ad in ads} == {"abc123", "def456"}


def test_detail_parser_reads_metadata_jsonld_and_public_location():
    html = (FIXTURES / "divar_detail.html").read_text(encoding="utf-8")
    ad = DivarParser().parse_detail(html, url="https://divar.ir/v/sample/abc123")
    assert ad.title == "فروشگاه نمونه | گوشی نو"
    assert ad.description == "شرح عمومی آگهی"
    assert ad.category_path == ["موبایل"]
    assert ad.location == {"city": "دزفول", "province": "خوزستان"}


def test_fingerprint_is_stable_after_whitespace_normalization():
    common = {"source_record_id": "abc123", "source_url": "https://divar.ir/v/a/abc123"}
    first = NormalizedAd.build(**common, title="عنوان   نمونه", description="متن  آگهی")
    second = NormalizedAd.build(**common, title=" عنوان نمونه ", description=" متن آگهی ")
    assert first.content_fingerprint == second.content_fingerprint
    assert len(first.content_fingerprint) == 64


@pytest.mark.parametrize("url", [
    "http://divar.ir/v/a/abc123",
    "https://example.com/v/a/abc123",
    "https://evil@divar.ir/v/a/abc123",
    "https://divar.ir:444/v/a/abc123",
    "https://divar.ir/search/abc123",
])
def test_ad_url_validation(url):
    with pytest.raises(ValueError):
        extract_ad_id(url)


def test_client_rejects_non_divar_search_url():
    client = DivarClient(min_interval_seconds=0)
    with pytest.raises(ValueError):
        asyncio.run(client.fetch_search_html("https://example.com/s/tehran"))


def test_client_request_cap_and_manual_stop():
    async def scenario():
        client = DivarClient(min_interval_seconds=0, max_requests=1)
        await client._turn()
        with pytest.raises(DivarClientError, match="سقف"):
            await client._turn()
        with pytest.raises(DivarClientError):
            await client._turn()
        stopped = DivarClient(min_interval_seconds=0)
        await stopped.stop()
        with pytest.raises(DivarClientError):
            await stopped._turn()
    asyncio.run(scenario())


def test_429_stops_client_without_retry(monkeypatch):
    from app.divar_adapter import DivarRateLimitError

    async def scenario():
        client = DivarClient(min_interval_seconds=0)
        def rate_limited(_url):
            raise DivarRateLimitError("429")
        monkeypatch.setattr(client, "_fetch", rate_limited)
        with pytest.raises(DivarRateLimitError):
            await client.fetch_search_html("https://divar.ir/s/tehran")
        assert client.stopped.is_set()
        assert client.count == 1
    asyncio.run(scenario())


def test_postgres_schema_has_dedup_and_version_constraints():
    compact = "".join(SCHEMA_SQL.split()).upper()
    assert "UNIQUE(SOURCE,SOURCE_RECORD_ID)" in compact
    assert "UNIQUE(AD_ID,VERSION_NUMBER)" in compact
    assert "REFERENCESADS(ID)" in compact


class FakeCursor:
    def __init__(self, db):
        self.db, self.row = db, None

    def execute(self, query, params=None):
        sql = " ".join(query.split()).upper()
        if sql.startswith("INSERT INTO ADS"):
            key = params[2]
            if key not in self.db.ads:
                self.db.ads[key] = [params[0], params[10]]
                self.row = (params[0],)
            else:
                self.row = None
        elif sql.startswith("SELECT ID,CONTENT_FINGERPRINT FROM ADS"):
            row = self.db.ads[params[1]]
            self.row = (row[0], row[1])
        elif sql.startswith("UPDATE ADS SET SOURCE_URL"):
            row = next(x for x in self.db.ads.values() if x[0] == params[-1])
            row[1] = params[7]
        elif sql.startswith("INSERT INTO AD_VERSIONS"):
            self.db.versions.append(params)
        elif sql.startswith("UPDATE ADS SET LAST_SEEN_AT"):
            self.db.seen += 1

    def fetchone(self):
        row, self.row = self.row, None
        return row

    def close(self):
        pass


class FakeConnection:
    def __init__(self):
        self.ads, self.versions, self.seen = {}, [], 0
        self.commits = self.rollbacks = 0

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        pass


def _ad(title):
    return NormalizedAd.build(source_record_id="abc123",
        source_url="https://divar.ir/v/a/abc123", title=title,
        observed_at=datetime.now(UTC))


def test_repository_deduplicates_unchanged_content_and_versions_changes():
    db = FakeConnection()
    repository = PostgresAdRepository(lambda: db)
    first_id, created, changed = repository.save(_ad("عنوان اول"))
    same_id, created_again, changed_again = repository.save(_ad("عنوان اول"))
    repository.save(_ad("عنوان دوم"))
    assert first_id == same_id
    assert (created, changed) == (True, True)
    assert (created_again, changed_again) == (False, False)
    assert len(db.versions) == 2
    assert db.seen == 1
    assert db.commits == 3



def test_postgres_extra_driver_is_installed_in_ci():
    import psycopg

    assert psycopg.__version__



def test_postgres_repository_real_roundtrip_when_database_is_available():
    import os

    dsn = os.getenv("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("TEST_DATABASE_URL is not configured")

    import psycopg

    with psycopg.connect(dsn) as connection, connection.cursor() as cursor:
        cursor.execute("DROP TABLE IF EXISTS ad_versions")
        cursor.execute("DROP TABLE IF EXISTS ads")

    repository = PostgresAdRepository(lambda: psycopg.connect(dsn))
    repository.initialize()
    first_id, created, changed = repository.save(_ad("نسخه الف"))
    same_id, created_again, changed_again = repository.save(_ad("نسخه الف"))
    third_id, created_third, changed_third = repository.save(_ad("نسخه ب"))
    fourth_id, created_fourth, changed_fourth = repository.save(_ad("نسخه الف"))

    assert first_id == same_id == third_id == fourth_id
    assert (created, changed) == (True, True)
    assert (created_again, changed_again) == (False, False)
    assert (created_third, changed_third) == (False, True)
    assert (created_fourth, changed_fourth) == (False, True)

    with psycopg.connect(dsn) as connection, connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM ads")
        assert cursor.fetchone()[0] == 1
        cursor.execute("SELECT version_number FROM ad_versions ORDER BY version_number")
        assert [row[0] for row in cursor.fetchall()] == [1, 2, 3]
        cursor.execute("DROP TABLE ad_versions")
        cursor.execute("DROP TABLE ads")



def test_ingestion_service_connects_parser_to_repository():
    from app.ingestion.divar import DivarIngestionService

    html = (FIXTURES / "divar_search.html").read_text(encoding="utf-8")

    detail_html = (FIXTURES / "divar_detail.html").read_text(encoding="utf-8")

    class StubClient:
        async def fetch_search_html(self, _url):
            return html

        async def fetch_ad_html(self, _url):
            return detail_html

    class MemoryRepository:
        def __init__(self):
            self.rows = {}

        def save(self, ad):
            current = self.rows.get(ad.source_record_id)
            if current is None:
                self.rows[ad.source_record_id] = ad
                return ad.id, True, True
            if current.content_fingerprint == ad.content_fingerprint:
                return current.id, False, False
            self.rows[ad.source_record_id] = ad
            return ad.id, False, True

    repository = MemoryRepository()
    service = DivarIngestionService(client=StubClient(), repository=repository)
    first = asyncio.run(service.ingest("https://divar.ir/s/tehran"))
    second = asyncio.run(service.ingest("https://divar.ir/s/tehran"))

    assert (first.collected, first.created, first.updated, first.unchanged) == (2, 2, 0, 0)
    assert (second.collected, second.created, second.updated, second.unchanged) == (2, 0, 0, 2)
    assert len(repository.rows) == 2
    assert repository.rows["abc123"].description == "شرح عمومی آگهی"
    assert repository.rows["abc123"].category_path == ["موبایل"]
    assert repository.rows["abc123"].location == {"city": "دزفول", "province": "خوزستان"}


def test_client_rejects_non_divar_ad_detail_url():
    client = DivarClient(min_interval_seconds=0)
    with pytest.raises(ValueError):
        asyncio.run(client.fetch_ad_html("https://example.com/v/a/abc123"))


def test_cli_requires_explicit_search_url():
    from app.commands.collect_divar import build_parser

    args = build_parser().parse_args(["--url", "https://divar.ir/s/tehran"])
    assert args.url == "https://divar.ir/s/tehran"
    assert args.min_interval == 3.0
    assert args.max_requests == 20
