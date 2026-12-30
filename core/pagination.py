"""Pagination classes for CloudVault APIs."""
from __future__ import annotations

from rest_framework.pagination import PageNumberPagination


class StandardResultsSetPagination(PageNumberPagination):
    """Standard page-number pagination with configurable page_size query param."""

    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 200


class LargeResultsSetPagination(PageNumberPagination):
    """Larger pagination window for audit logs and analytics endpoints."""

    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 500
