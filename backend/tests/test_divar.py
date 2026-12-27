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


def test_parser_extracts_public_metadata_and_fingerprint():
    html = """<html><head><meta property="og:title" content="مغازه تجاری">
    <meta property="og:description" content="توضیحات آگهی">
    <meta property="article:section" content="املاک"></head><body></body></html>"""
    result = parse_divar_html("https://divar.ir/v/abc123", html)
    assert result["source_record_id"] == "abc123"
    assert result["title"] == "مغازه تجاری"
    assert result["description"] == "توضیحات آگهی"
    assert result["category_path"] == ["املاک"]
    assert len(result["content_fingerprint"]) == 64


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
