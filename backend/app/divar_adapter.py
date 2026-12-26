"""محل اتصال کنترل‌شده به آگهی‌های عمومی دیوار؛ بدون ورود یا دورزدن محدودیت‌ها."""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import time
from datetime import UTC, datetime
from html.parser import HTMLParser
from typing import Literal
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID, uuid4

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, HttpUrl

ALLOWED_HOSTS = {"divar.ir", "www.divar.ir"}


class NormalizedAd(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)
    id: UUID = Field(default_factory=uuid4)
    source: Literal["divar"] = "divar"
    source_record_id: str = Field(min_length=1, max_length=160)
    source_url: HttpUrl
    title: str = Field(min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=20_000)
    category_path: list[str] = Field(default_factory=lambda: ["نامشخص"], min_length=1, max_length=12)
    location: dict[str, str] | None = None
    observed_at: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))
    collected_at: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))
    content_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")

    @classmethod
    def build(cls, *, source_record_id: str, source_url: str, title: str,
              description: str | None = None, category_path: list[str] | None = None,
              location: dict[str, str] | None = None,
              observed_at: datetime | None = None) -> NormalizedAd:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,160}", source_record_id):
            raise ValueError("شناسه آگهی نامعتبر است")
        if extract_ad_id(source_url) != source_record_id:
            raise ValueError("شناسه آگهی با URL منبع تطبیق ندارد")
        title = " ".join(title.split())
        description = " ".join(description.split()) if description else None
        categories = [x.strip() for x in (category_path or ["نامشخص"]) if x.strip()] or ["نامشخص"]
        canonical = json.dumps({"title": title, "description": description,
                                "category_path": categories, "location": location},
                               ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return cls(source_record_id=source_record_id, source_url=source_url, title=title,
                   description=description, category_path=categories, location=location,
                   observed_at=observed_at or datetime.now(UTC),
                   collected_at=datetime.now(UTC),
                   content_fingerprint=hashlib.sha256(canonical.encode()).hexdigest())


def extract_ad_id(url: str) -> str:
    parts = urlsplit(url)
    segments = [x for x in parts.path.split("/") if x]
    if (parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS
            or parts.port not in (None, 443) or parts.username is not None
            or parts.password is not None):
        raise ValueError("فقط HTTPS عمومی divar.ir پذیرفته می‌شود")
    if len(segments) < 3 or segments[0] != "v":
        raise ValueError("URL جزئیات آگهی معتبر نیست")
    ad_id = segments[-1]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,160}", ad_id):
        raise ValueError("شناسه آگهی نامعتبر است")
    return ad_id


class _HTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self.json_ld: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.script = False
        self.script_type = ""
        self.script_data: list[str] = []
        self.href: str | None = None
        self.anchor_data: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k.lower(): v or "" for k, v in attrs}
        if tag == "meta":
            key = a.get("property") or a.get("name")
            if key and a.get("content"):
                self.meta[key.lower()] = a["content"].strip()
        elif tag == "script":
            self.script, self.script_type, self.script_data = True, a.get("type", "").lower(), []
        elif tag == "a" and a.get("href"):
            self.href, self.anchor_data = a["href"], []

    def handle_data(self, data: str) -> None:
        if self.script:
            self.script_data.append(data)
        if self.href is not None:
            self.anchor_data.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self.script:
            if self.script_type == "application/ld+json":
                self.json_ld.append("".join(self.script_data))
            self.script, self.script_type, self.script_data = False, "", []
        elif tag == "a" and self.href is not None:
            self.links.append((self.href, " ".join("".join(self.anchor_data).split())))
            self.href, self.anchor_data = None, []


def _json_records(parser: _HTML) -> list[dict]:
    found: list[dict] = []

    def walk(value: object) -> None:
        if isinstance(value, dict):
            found.append(value)
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    for raw in parser.json_ld:
        try:
            walk(json.loads(raw))
        except (json.JSONDecodeError, TypeError):
            continue
    return found


def _first(records: list[dict], key: str) -> str | None:
    for item in records:
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return " ".join(value.split())
    return None


class DivarParser:
    def parse_search_results(self, html: str, *, base_url: str,
                             observed_at: datetime | None = None) -> list[NormalizedAd]:
        parser = _HTML()
        parser.feed(html)
        result: dict[str, NormalizedAd] = {}
        for href, title in parser.links:
            absolute = urljoin(base_url, href)
            try:
                ad_id = extract_ad_id(absolute)
            except ValueError:
                continue
            if title and ad_id not in result:
                result[ad_id] = NormalizedAd.build(source_record_id=ad_id,
                    source_url=absolute, title=title, observed_at=observed_at)
        return list(result.values())

    def parse_detail(self, html: str, *, url: str,
                     observed_at: datetime | None = None) -> NormalizedAd:
        ad_id = extract_ad_id(url)
        parser = _HTML()
        parser.feed(html)
        records = _json_records(parser)
        title = parser.meta.get("og:title") or _first(records, "name") or parser.meta.get("twitter:title")
        description = (parser.meta.get("og:description") or parser.meta.get("description")
                       or _first(records, "description"))
        if not title:
            raise ValueError("عنوان آگهی از HTML قابل استخراج نیست")
        category = _first(records, "category")
        location = None
        for item in records:
            address = item.get("address")
            if isinstance(address, dict):
                location = {k: v for k, v in {
                    "city": address.get("addressLocality"),
                    "province": address.get("addressRegion")}.items()
                    if isinstance(v, str) and v.strip()} or None
                if location:
                    break
        return NormalizedAd.build(source_record_id=ad_id, source_url=url, title=title,
            description=description, category_path=[category] if category else None,
            location=location, observed_at=observed_at)


class DivarClientError(RuntimeError):
    pass


class DivarRateLimitError(DivarClientError):
    pass


class _SameHostRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if (target.scheme != "https" or target.hostname not in ALLOWED_HOSTS
                or target.port not in (None, 443) or target.username is not None
                or target.password is not None):
            raise DivarClientError("تغییرمسیر به مقصد غیرمجاز رد شد")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class DivarClient:
    def __init__(self, *, min_interval_seconds: float = 3.0, max_requests: int = 20,
                 timeout_seconds: float = 15.0, max_response_bytes: int = 3_000_000) -> None:
        if min_interval_seconds < 0 or max_requests < 1:
            raise ValueError("محدودیت نرخ یا تعداد درخواست نامعتبر است")
        self.interval, self.max_requests = min_interval_seconds, max_requests
        self.timeout, self.max_bytes = timeout_seconds, max_response_bytes
        self.count, self.last = 0, 0.0
        self.lock, self.stopped = asyncio.Lock(), asyncio.Event()

    async def stop(self) -> None:
        self.stopped.set()

    async def _turn(self) -> None:
        async with self.lock:
            if self.stopped.is_set():
                raise DivarClientError("کلاینت متوقف شده است")
            if self.count >= self.max_requests:
                self.stopped.set()
                raise DivarClientError("سقف درخواست‌های این اجرا تکمیل شد")
            delay = self.interval - (time.monotonic() - self.last)
            if delay > 0:
                try:
                    await asyncio.wait_for(self.stopped.wait(), timeout=delay)
                except TimeoutError:
                    pass
                if self.stopped.is_set():
                    raise DivarClientError("کلاینت هنگام انتظار متوقف شد")
            self.count += 1
            self.last = time.monotonic()

    async def fetch_search_html(self, url: str) -> str:
        parts = urlsplit(url)
        if (parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS
                or not parts.path.startswith("/s/") or parts.username is not None
                or parts.password is not None or parts.port not in (None, 443)):
            raise ValueError("فقط URL جست‌وجوی عمومی HTTPS دیوار پذیرفته می‌شود")
        return await self._fetch_validated(url)

    async def fetch_ad_html(self, url: str) -> str:
        extract_ad_id(url)
        return await self._fetch_validated(url)

    async def _fetch_validated(self, url: str) -> str:
        await self._turn()
        try:
            return await asyncio.to_thread(self._fetch, url)
        except DivarClientError:
            await self.stop()
            raise

    def _fetch(self, url: str) -> str:
        request = Request(url, headers={"Accept": "text/html",
            "User-Agent": "MYD-Business-Opportunity-Engine/0.1"})
        try:
            opener = build_opener(_SameHostRedirect())
            with opener.open(request, timeout=self.timeout) as response:
                if response.headers.get_content_type() not in {"text/html", "application/xhtml+xml"}:
                    raise DivarClientError("پاسخ منبع HTML نیست")
                body = response.read(self.max_bytes + 1)
                if len(body) > self.max_bytes:
                    raise DivarClientError("اندازه پاسخ از سقف مجاز بیشتر است")
                return body.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
        except HTTPError as exc:
            if exc.code == 429:
                raise DivarRateLimitError("پاسخ 429؛ جمع‌آوری متوقف شد") from exc
            if exc.code in {401, 403, 451}:
                raise DivarClientError(f"محدودیت دسترسی HTTP {exc.code}") from exc
            raise DivarClientError(f"خطای HTTP {exc.code}") from exc
        except URLError as exc:
            raise DivarClientError(f"خطای شبکه: {exc.reason}") from exc


class DivarCollectionService:
    def __init__(self, client: DivarClient, parser: DivarParser | None = None) -> None:
        self.client, self.parser = client, parser or DivarParser()

    async def collect(self, search_url: str) -> list[NormalizedAd]:
        html = await self.client.fetch_search_html(search_url)
        return self.parser.parse_search_results(html, base_url=search_url, observed_at=datetime.now(UTC))
