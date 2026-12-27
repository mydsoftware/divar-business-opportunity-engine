from __future__ import annotations

import hashlib
import http.client
import ipaddress
import json
import re
import socket
import ssl
from datetime import UTC, datetime
from html.parser import HTMLParser
from urllib.parse import urlparse

from app.config import MAX_AD_RESPONSE_BYTES


class AdapterError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def validate_divar_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in {"divar.ir", "www.divar.ir"}:
        raise AdapterError("INVALID_SOURCE_URL", "فقط نشانی HTTPS متعلق به divar.ir پذیرفته می‌شود.")
    if parsed.username or parsed.password or parsed.port not in (None, 443) or parsed.fragment:
        raise AdapterError("INVALID_SOURCE_URL", "نشانی دارای اطلاعات ورود، پورت یا fragment غیرمجاز است.")
    if not parsed.path.startswith("/v/") or len(parsed.path.split("/")) < 3:
        raise AdapterError("INVALID_AD_URL", "نشانی باید مربوط به صفحه جزئیات یک آگهی باشد.")
    return url


def _resolve_public_ip(host: str) -> str:
    try:
        records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise AdapterError("DNS_LOOKUP_FAILED", "نام میزبان دیوار قابل resolve نیست.") from exc
    addresses = []
    for record in records:
        address = record[4][0]
        parsed = ipaddress.ip_address(address)
        if not parsed.is_global:
            raise AdapterError("NON_PUBLIC_SOURCE_IP", "میزبان منبع به IP غیرعمومی resolve شده است.")
        addresses.append(address)
    if not addresses:
        raise AdapterError("DNS_LOOKUP_FAILED", "هیچ IP عمومی برای میزبان منبع پیدا نشد.")
    return addresses[0]


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """Connect to a validated IP while retaining TLS SNI and certificate hostname validation."""

    def __init__(self, host: str, address: str, timeout: float):
        super().__init__(host, 443, timeout=timeout, context=ssl.create_default_context())
        self._resolved_address = address

    def connect(self) -> None:
        raw = socket.create_connection(
            (self._resolved_address, self.port), self.timeout, self.source_address
        )
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host)


class _MetadataParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self.title_parts: list[str] = []
        self.in_title = False
        self.json_ld: list[str] = []
        self._capture_json = False
        self._json_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {k.lower(): (v or "") for k, v in attrs}
        if tag.lower() == "meta":
            key = values.get("property") or values.get("name") or values.get("itemprop")
            if key and values.get("content"):
                self.meta[key.lower()] = values["content"].strip()
        elif tag.lower() == "title":
            self.in_title = True
        elif tag.lower() == "script" and values.get("type", "").lower() == "application/ld+json":
            self._capture_json = True
            self._json_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False
        if tag.lower() == "script" and self._capture_json:
            self.json_ld.append("".join(self._json_parts))
            self._capture_json = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self._capture_json:
            self._json_parts.append(data)


def _jsonld_values(parser: _MetadataParser) -> dict:
    for raw in parser.json_ld:
        try:
            value = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            continue
        candidates = value if isinstance(value, list) else [value]
        for candidate in candidates:
            if isinstance(candidate, dict) and candidate.get("@type") in {
                "Product", "Offer", "Service", "Thing"
            }:
                return candidate
    return {}


def parse_divar_html(url: str, html: str) -> dict:
    safe_url = validate_divar_url(url)
    parser = _MetadataParser()
    parser.feed(html[:MAX_AD_RESPONSE_BYTES])
    structured = _jsonld_values(parser)
    title = (
        parser.meta.get("og:title")
        or parser.meta.get("twitter:title")
        or str(structured.get("name") or "")
        or " ".join(parser.title_parts)
    ).strip()
    description = (
        parser.meta.get("og:description")
        or parser.meta.get("description")
        or parser.meta.get("twitter:description")
        or str(structured.get("description") or "")
    ).strip() or None
    title = re.sub(r"\s+", " ", title)[:300]
    if not title:
        raise AdapterError("AD_PARSE_EMPTY", "عنوان آگهی در محتوای دریافتی پیدا نشد.")
    path_parts = [part for part in urlparse(safe_url).path.split("/") if part]
    source_record_id = path_parts[-1][:160]
    if not source_record_id:
        raise AdapterError("AD_PARSE_ID_MISSING", "شناسه آگهی از نشانی قابل استخراج نیست.")
    category = parser.meta.get("article:section") or parser.meta.get("product:category")
    category_path = [category[:80]] if category else ["نامشخص"]
    observed_at = datetime.now(UTC).isoformat()
    fingerprint_data = json.dumps(
        {"title": title, "description": description, "category_path": category_path},
        ensure_ascii=False, sort_keys=True,
    )
    fingerprint = hashlib.sha256(fingerprint_data.encode("utf-8")).hexdigest()
    return {
        "source": "divar",
        "source_record_id": source_record_id,
        "source_url": safe_url,
        "title": title,
        "description": description,
        "category_path": category_path,
        "observed_at": observed_at,
        "content_fingerprint": fingerprint,
    }


def fetch_divar_ad(url: str) -> dict:
    safe_url = validate_divar_url(url)
    parsed = urlparse(safe_url)
    host = parsed.hostname or ""
    address = _resolve_public_ip(host)
    path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
    connection = _PinnedHTTPSConnection(host, address, timeout=12)
    try:
        connection.request(
            "GET",
            path,
            headers={
                "Host": host,
                "User-Agent": "MYD-BusinessOpportunityEngine/0.1 (+local-user-request)",
                "Accept": "text/html,application/xhtml+xml",
                "Connection": "close",
            },
        )
        response = connection.getresponse()
        if response.status in {301, 302, 303, 307, 308}:
            raise AdapterError("REDIRECT_BLOCKED", "تغییرمسیر منبع پذیرفته نشد.")
        if response.status in {401, 403, 429, 451}:
            raise AdapterError(
                "SOURCE_PROTECTION",
                f"منبع درخواست را با وضعیت {response.status} رد کرد؛ دریافت متوقف شد.",
            )
        if response.status < 200 or response.status >= 300:
            raise AdapterError("SOURCE_HTTP_ERROR", f"پاسخ HTTP منبع: {response.status}")
        if "html" not in response.getheader("Content-Type", "").lower():
            raise AdapterError("UNSUPPORTED_CONTENT_TYPE", "پاسخ منبع HTML نیست.")
        body = response.read(MAX_AD_RESPONSE_BYTES + 1)
    except AdapterError:
        raise
    except (TimeoutError, OSError, http.client.HTTPException, ssl.SSLError) as exc:
        raise AdapterError("SOURCE_NETWORK_ERROR", "ارتباط امن با منبع برقرار نشد.") from exc
    finally:
        connection.close()
    if len(body) > MAX_AD_RESPONSE_BYTES:
        raise AdapterError("RESPONSE_TOO_LARGE", "حجم پاسخ از سقف ۲ مگابایت بیشتر است.")
    return parse_divar_html(safe_url, body.decode("utf-8", errors="replace"))
