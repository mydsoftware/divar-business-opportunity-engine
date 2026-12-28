import json
import socket

import pytest
from app.divar import AdapterError, _resolve_public_ip, parse_divar_html, validate_divar_url


def test_url_validation_accepts_only_divar_detail_pages():
    assert validate_divar_url("https://divar.ir/v/abc123").endswith("abc123")
    for url in [
        "http://divar.ir/v/abc", "https://example.com/v/abc",
        "https://divar.ir/s/tehran", "https://divar.ir.evil.test/v/abc",
        "https://user@divar.ir/v/abc", "https://divar.ir:8443/v/abc",
        "https://divar.ir:invalid/v/abc",
    ]:
        with pytest.raises(AdapterError):
            validate_divar_url(url)


def _structured_fixture():
    state = {
        "currentPost": {
            "post": {
            "category": "apartment-sell",
            "city": {"name": "دزفول"},
            "seo": {"breadcrumbs": [
                {"name": "فروش آپارتمان"}, {"name": "فروش مسکونی"}, {"name": "املاک"},
                {"name": "0"}, {"name": "23"}, {"name": "دیوار"}
            ]},
            "sections": {
                "TITLE": [
                    {"dto": {"data": {"title": "135متر/سه خواب /مولوی"}}},
                    {"dto": {"data": {"title": "ماه پیش در دزفول، خ میثم تمار",
                        "widget_list": [{"data": {"text": "انتشار آگهی: ۷ آبان ۱۴۰۵، ۱۱:۵۱\nآخرین به‌روز‌رسانی: ۷ دی ۱۴۰۵، ۱۱:۲۵"}}]}}},
                ],
                "DESCRIPTION": [{"dto": {"data": {"@type": "type.googleapis.com/widgets.DescriptionRowData",
                    "text": "توضیحات ملک\nپارکینگ و آسانسور"}}}],
                "LIST_DATA": [
                    {"dto": {"widget_type": "GROUP_INFO_ROW", "data": {"items": [
                        {"title": "متراژ", "value": "۱۳۵"}, {"title": "ساخت", "value": "۱۴۰۵"},
                        {"title": "اتاق", "value": "۳"}]}}},
                    {"dto": {"widget_type": "UNEXPANDABLE_ROW", "data": {"title": "قیمت کل", "value": "۱۴,۴۰۰,۰۰۰,۰۰۰ تومان"}}},
                    {"dto": {"widget_type": "UNEXPANDABLE_ROW", "data": {"title": "قیمت هر متر", "value": "۱۰۶,۶۶۶,۰۰۰ تومان"}}},
                    {"dto": {"widget_type": "UNEXPANDABLE_ROW", "data": {"title": "طبقه", "value": "۱ از ۷"}}},
                    {"dto": {"widget_type": "GROUP_FEATURE_ROW", "data": {"items": [
                        {"title": "آسانسور", "available": True}, {"title": "پارکینگ", "available": True},
                        {"title": "انباری", "available": True}]}}},
                    {"dto": {"widget_type": "SELECTOR_ROW", "data": {"action": {"payload": {"modal_page": {"widget_list": [
                        {"widget_type": "UNEXPANDABLE_ROW", "data": {"title": "تعداد واحد در طبقه", "value": "۲"}},
                        {"widget_type": "UNEXPANDABLE_ROW", "data": {"title": "تعداد کل طبقات ساختمان", "value": "۷"}}
                    ]}}}}}},
                ]
            }
            }
        }
    }
    return '<html><head><meta property="og:title" content="فروش آپارتمان"></head><body><script>window.__PRELOADED_STATE__ = ' + json.dumps(state, ensure_ascii=False) + ';</script></body></html>'


def test_parser_extracts_structured_property_data_from_preloaded_state():
    result = parse_divar_html("https://divar.ir/v/sample123", _structured_fixture())
    data = result["property_data"]
    assert result["title"] == "فروش آپارتمان"
    assert result["description"] == "توضیحات ملک\nپارکینگ و آسانسور"
    assert result["category_path"] == ["املاک", "فروش مسکونی", "فروش آپارتمان"]
    assert data["transaction_type"] == "فروش"
    assert data["property_type"] == "فروش آپارتمان"
    assert data["city"] == "دزفول"
    assert data["area_sqm"] == 135
    assert data["rooms"] == 3
    assert data["build_year"] == 1405
    assert data["total_price_toman"] == 14400000000
    assert data["price_per_sqm_toman"] == 106666000
    assert data["floor_number"] == 1
    assert data["building_floors"] == 7
    assert data["units_per_floor"] == 2
    assert data["features"] == ["آسانسور", "انباری", "پارکینگ"]
    assert data["published_at_text"] == "۷ آبان ۱۴۰۵، ۱۱:۵۱"
    assert data["updated_at_text"] == "۷ دی ۱۴۰۵، ۱۱:۲۵"
    assert "contact" not in result and "phone" not in data
    assert len(result["content_fingerprint"]) == 64


def test_parser_falls_back_to_metadata_when_preloaded_json_is_malformed():
    html = """<html><head><meta property="og:title" content="عنوان جایگزین">
    <meta property="og:description" content="توضیح جایگزین"></head>
    <script>window.__PRELOADED_STATE__ = {broken json};</script></html>"""
    result = parse_divar_html("https://divar.ir/v/fallback1", html)
    assert result["title"] == "عنوان جایگزین"
    assert result["description"] == "توضیح جایگزین"
    assert result["property_data"] == {}


def test_parser_redacts_phone_numbers_from_public_description():
    html = """<meta property="og:title" content="آگهی">
    <meta property="og:description" content="توضیح تماس 09123456789 و ۰۹۱۲۱۲۳۴۵۶۷؛ سال ۱۴۰۵">"""
    result = parse_divar_html("https://divar.ir/v/phone123", html)
    assert "09123456789" not in result["description"]
    assert "۰۹۱۲۱۲۳۴۵۶۷" not in result["description"]
    assert result["description"].count("[شماره تماس حذف شد]") == 2
    assert "۱۴۰۵" in result["description"]


def test_parser_rejects_empty_title():
    with pytest.raises(AdapterError, match="عنوان"):
        parse_divar_html("https://divar.ir/v/abc123", "<html><body>empty</body></html>")


def test_dns_resolution_rejects_private_addresses(monkeypatch):
    monkeypatch.setattr(
        socket, "getaddrinfo",
        lambda *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))],
    )
    with pytest.raises(AdapterError) as error:
        _resolve_public_ip("divar.ir")
    assert error.value.code == "NON_PUBLIC_SOURCE_IP"
