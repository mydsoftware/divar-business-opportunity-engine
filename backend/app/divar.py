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
        self.preloaded_state = None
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
            raw = "".join(self._json_parts)
            self.json_ld.append(raw)
            self._capture_json = False
            if self.preloaded_state is None and "__PRELOADED_STATE__" in raw:
                self.preloaded_state = _extract_preloaded_state(raw)

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if self._capture_json:
            self._json_parts.append(data)
        elif self.preloaded_state is None and "__PRELOADED_STATE__" in data:
            self.preloaded_state = _extract_preloaded_state(data)


def _extract_preloaded_state(raw: str) -> dict | None:
    marker = re.search(r"window\.__PRELOADED_STATE__\s*=\s*", raw)
    if not marker:
        return None
    try:
        value, _ = json.JSONDecoder().raw_decode(raw[marker.end():])
    except (json.JSONDecodeError, TypeError):
        return None
    return value if isinstance(value, dict) else None


def _jsonld_values(parser: _MetadataParser) -> dict:
    for raw in parser.json_ld:
        try:
            value = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            continue
        for candidate in (value if isinstance(value, list) else [value]):
            if isinstance(candidate, dict) and candidate.get("@type") in {"Product", "Offer", "Service", "Thing"}:
                return candidate
    return {}


def _digits(value: str) -> str:
    return value.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))


def _number(value: object) -> int | None:
    if value is None:
        return None
    cleaned = re.sub(r"[^0-9]", "", _digits(str(value)))
    return int(cleaned) if cleaned else None


def _redact_phone_numbers(value: str) -> str:
    normalized = _digits(value)
    pattern = re.compile(r"(?<!\d)(?:\+?98|0)?9\d{9}(?!\d)|(?<!\d)0\d{10}(?!\d)")
    matches = list(pattern.finditer(normalized))
    if not matches:
        return value
    parts, cursor = [], 0
    for match in matches:
        parts.extend((value[cursor:match.start()], "[شماره تماس حذف شد]"))
        cursor = match.end()
    parts.append(value[cursor:])
    return "".join(parts)


def _property_data(state: dict) -> tuple[dict, str | None, list[str], str | None]:
    post = state.get("currentPost", {}).get("post", {})
    sections = post.get("sections", {})
    seo = post.get("seo", {})
    categories = [str(x["name"]) for x in reversed(seo.get("breadcrumbs", []))
                  if x.get("name") and x["name"] not in {"دیوار", "0"} and not str(x["name"]).isdigit()]
    if not categories:
        categories = [str(x.get("title")) for item in sections.get("BREADCRUMB", [])
                      for x in item.get("dto", {}).get("data", {}).get("parent_items", []) if x.get("title")]

    title = None
    for item in sections.get("TITLE", []):
        data = item.get("dto", {}).get("data", {})
        if data.get("title") and not title:
            title = str(data["title"])

    description = None
    for item in sections.get("DESCRIPTION", []):
        data = item.get("dto", {}).get("data", {})
        if data.get("@type", "").endswith("DescriptionRowData") and data.get("text"):
            description = str(data["text"])
            break

    result = {
        "transaction_type": ("فروش" if str(post.get("category", "")).endswith("-sell") else
                            "اجاره" if str(post.get("category", "")).endswith("-rent") else None),
        "property_type": categories[-1] if categories else None,
        "city": (post.get("city") or {}).get("name"),
        "location_label": None,
        "area_sqm": None, "rooms": None, "build_year": None,
        "total_price_toman": None, "price_per_sqm_toman": None,
        "floor_number": None, "building_floors": None, "units_per_floor": None,
        "features": [], "published_at_text": None, "updated_at_text": None,
    }
    info_keys = {"متراژ": "area_sqm", "اتاق": "rooms", "ساخت": "build_year"}
    price_keys = {"قیمت کل": "total_price_toman", "قیمت هر متر": "price_per_sqm_toman"}
    feature_names, floor_value = [], None
    for item in sections.get("LIST_DATA", []):
        dto = item.get("dto", {})
        data = dto.get("data", {})
        kind = dto.get("widget_type", "")
        if kind == "GROUP_INFO_ROW":
            for entry in data.get("items", []):
                key = info_keys.get(entry.get("title"))
                if key:
                    result[key] = _number(entry.get("value"))
        elif kind == "UNEXPANDABLE_ROW":
            label, value = data.get("title"), data.get("value")
            if label in price_keys:
                result[price_keys[label]] = _number(value)
            elif label == "طبقه":
                floor_value = str(value)
        elif kind == "GROUP_FEATURE_ROW":
            feature_names.extend(str(x["title"]) for x in data.get("items", [])
                                 if x.get("title") and x.get("available") is True)
        elif kind == "SELECTOR_ROW":
            widgets = data.get("action", {}).get("payload", {}).get("modal_page", {}).get("widget_list", [])
            for widget in widgets:
                wd = widget.get("data", {})
                label, value = wd.get("title"), wd.get("value")
                if label == "تعداد واحد در طبقه":
                    result["units_per_floor"] = _number(value)
                elif label == "تعداد کل طبقات ساختمان":
                    result["building_floors"] = _number(value)
                elif widget.get("widget_type") == "FEATURE_ROW" and label and wd.get("available") is True:
                    feature_names.append(str(label))
        

    if floor_value:
        match = re.search(r"(\d+)\s*از\s*(\d+)", _digits(floor_value))
        if match:
            result["floor_number"] = int(match.group(1))
            result["building_floors"] = result["building_floors"] or int(match.group(2))
    result["features"] = sorted(set(feature_names))

    for item in sections.get("TITLE", []):
        item_data = item.get("dto", {}).get("data", {})
        if item_data.get("title", "").startswith("ماه "):
            result["location_label"] = str(item_data["title"])
        for widget in item_data.get("widget_list", []):
            text = widget.get("data", {}).get("text", "")
            if text:
                for line in text.splitlines():
                    line = line.strip()
                    if line.startswith("انتشار آگهی:"):
                        result["published_at_text"] = line.split(":", 1)[1].strip()
                    elif line.startswith("آخرین به‌روز‌رسانی:"):
                        result["updated_at_text"] = line.split(":", 1)[1].strip()
    return result, description, categories, title


def parse_divar_html(url: str, html: str) -> dict:
    safe_url = validate_divar_url(url)
    parser = _MetadataParser()
    parser.feed(html[:MAX_AD_RESPONSE_BYTES])
    structured = _jsonld_values(parser)
    state = parser.preloaded_state
    property_data, state_description, state_categories, state_title = (
        _property_data(state) if isinstance(state, dict) else ({}, None, [], None)
    )
    title = (parser.meta.get("og:title") or parser.meta.get("twitter:title")
             or str(structured.get("name") or "") or state_title or " ".join(parser.title_parts)).strip()
    description = (state_description or parser.meta.get("og:description")
                   or parser.meta.get("description") or parser.meta.get("twitter:description")
                   or str(structured.get("description") or ""))
    description = _redact_phone_numbers(re.sub(r"[ \t]+", " ", description).strip())[:20_000] or None
    title = re.sub(r"\s+", " ", title)[:300]
    if not title:
        raise AdapterError("AD_PARSE_EMPTY", "عنوان آگهی در محتوای دریافتی پیدا نشد.")
    parts = [part for part in urlparse(safe_url).path.split("/") if part]
    record_id = parts[-1][:160] if parts else ""
    if not record_id:
        raise AdapterError("AD_PARSE_ID_MISSING", "شناسه آگهی از نشانی قابل استخراج نیست.")
    category = parser.meta.get("article:section") or parser.meta.get("product:category")
    categories = state_categories or ([category[:80]] if category else ["نامشخص"])
    observed = datetime.now(UTC).isoformat()
    raw = json.dumps({"title": title, "description": description, "category_path": categories,
                      "property_data": property_data}, ensure_ascii=False, sort_keys=True)
    return {"source": "divar", "source_record_id": record_id, "source_url": safe_url,
            "title": title, "description": description, "category_path": categories,
            "property_data": property_data, "observed_at": observed,
            "content_fingerprint": hashlib.sha256(raw.encode("utf-8")).hexdigest()}


def fetch_divar_ad(url: str) -> dict:
    safe = validate_divar_url(url)
    parsed = urlparse(safe)
    host = parsed.hostname or ""
    address = _resolve_public_ip(host)
    path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
    connection = _PinnedHTTPSConnection(host, address, timeout=12)
    try:
        connection.request("GET", path, headers={"Host": host,
            "User-Agent": "MYD-BusinessOpportunityEngine/0.1 (+local-user-request)",
            "Accept": "text/html,application/xhtml+xml", "Connection": "close"})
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
