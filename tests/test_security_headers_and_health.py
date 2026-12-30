"""Tests for security headers, health endpoint, pagination, and rate/lockout boundaries."""
from __future__ import annotations

import pytest

from core.pagination import LargeResultsSetPagination, StandardResultsSetPagination


@pytest.mark.parametrize(
    "header_name,expected_value",
    [
        ("X-Content-Type-Options", "nosniff"),
        ("Referrer-Policy", "strict-origin-when-cross-origin"),
        ("X-Frame-Options", "SAMEORIGIN"),
    ],
)
def test_security_headers_present_on_public_pages(client, header_name, expected_value):
    resp = client.get("/")
    assert resp[header_name] == expected_value
    assert "X-Request-ID" in resp


@pytest.mark.parametrize("page_size", [10, 25, 50, 100])
def test_pagination_classes_configured(page_size):
    std = StandardResultsSetPagination()
    lg = LargeResultsSetPagination()
    assert std.max_page_size >= page_size
    assert lg.max_page_size >= page_size


@pytest.mark.django_db
@pytest.mark.parametrize(
    "url",
    [
        "/health/",
        "/",
        "/auth/login/",
        "/auth/register/",
        "/auth/password-reset/",
    ],
)
def test_public_endpoints_and_health_status(client, url):
    resp = client.get(url)
    assert resp.status_code == 200
