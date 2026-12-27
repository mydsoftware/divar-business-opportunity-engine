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
    try:
        parsed = urlparse(url)
        port = parsed.port
    except ValueError as exc:
        raise AdapterError("INVALID_SOURCE_URL", "ساختار URL یا پورت معتبر نیست.") from exc
    if parsed.scheme != "https" or parsed.hostname not in {"divar.ir", "www.divar.ir"}:
        raise AdapterError("INVALID_SOURCE_URL", "فقط نشانی HTTPS متعلق به divar.ir پذیرفته می‌شود.")
    if parsed.username or parsed.password or port not in (None, 443) or parsed.fragment:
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
        if not ipaddress.ip_address(address).is_global:
            raise AdapterError("NON_PUBLIC_SOURCE_IP", "میزبان منبع به IP غیرعمومی resolve شده است.")
        addresses.append(address)
    if not addresses:
        raise AdapterError("DNS_LOOKUP_FAILED", "هیچ IP عمومی برای میزبان منبع پیدا نشد.")
    return addresses[0]


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host: str, address: str, timeout: float):
        super().__init__(host, 443, timeout=timeout, context=ssl.create_default_context())
        self._resolved_address = address

    def connect(self) -> None:
        raw = socket.create_connection((self._resolved_address, self.port), self.timeout, self.source_address)
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host)


class _MetadataParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.title_parts = []
        self.in_title = False
        self.json_ld = []
        self._capture_json = False
        self._json_parts = []

    def handle_starttag(self, tag, attrs):
        values = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() == "meta":
            key = values.get("property") or values.get("name") or values.get("itemprop")
            if key and values.get("content"):
                self.meta[key.lower()] = values["content"].strip()
        elif tag.lower() == "title":
            self.in_title = True
        elif tag.lower() == "script" and values.get("type", "").lower() == "application/ld+json":
            self._capture_json = True
            self._json_parts = []

    def handle_endtag(self, tag):
        if tag.lower() == "title":
            self.in_title = False
        if tag.lower() == "script" and self._capture_json:
            self.json_ld.append("".join(self._json_parts))
            self._capture_json = False

    def handle_data(self, data):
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
            if isinstance(candidate, dict) and candidate.get("@type") in {"Product", "Offer", "Service", "Thing"}:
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
    parts = [part for part in urlparse(safe_url).path.split("/") if part]
    record_id = parts[-1][:160] if parts else ""
    if not record_id:
        raise AdapterError("AD_PARSE_ID_MISSING", "شناسه آگهی از نشانی قابل استخراج نیست.")
    category = parser.meta.get("article:section") or parser.meta.get("product:category")
    categories = [category[:80]] if category else ["نامشخص"]
    observed = datetime.now(UTC).isoformat()
    raw = json.dumps({"title": title, "description": description, "category_path": categories},
                     ensure_ascii=False, sort_keys=True)
    return {
        "source": "divar", "source_record_id": record_id, "source_url": safe_url,
        "title": title, "description": description, "category_path": categories,
        "observed_at": observed, "content_fingerprint": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
    }


def fetch_divar_ad(url: str) -> dict:
    safe = validate_divar_url(url)
    parsed = urlparse(safe)
    host = parsed.hostname or ""
    address = _resolve_public_ip(host)
    path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
    connection = _PinnedHTTPSConnection(host, address, timeout=12)
    try:
        connection.request("GET", path, headers={
            "Host": host,
            "User-Agent": "MYD-BusinessOpportunityEngine/0.1 (+local-user-request)",
            "Accept": "text/html,application/xhtml+xml",
            "Connection": "close",
        })
        response = connection.getresponse()
        if response.status in {301, 302, 303, 307, 308}:
            raise AdapterError("REDIRECT_BLOCKED", "تغییرمسیر منبع پذیرفته نشد.")
        if response.status in {401, 403, 429, 451}:
            raise AdapterError("SOURCE_PROTECTION", f"منبع درخواست را با وضعیت {response.status} رد کرد؛ دریافت متوقف شد.")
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
    return parse_divar_html(safe, body.decode("utf-8", errors="replace"))
