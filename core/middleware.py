"""Custom middleware for request tracing and security headers."""
from __future__ import annotations

import threading
import uuid

_request_local = threading.local()


def get_current_request_id() -> str | None:
    """Return the correlation request ID for the current thread, if any."""
    return getattr(_request_local, "request_id", None)


class RequestContextMiddleware:
    """Attach a unique X-Request-ID to every request/response for audit correlation."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.META.get("HTTP_X_REQUEST_ID") or str(uuid.uuid4())
        request.request_id = request_id
        _request_local.request_id = request_id
        try:
            response = self.get_response(request)
            response["X-Request-ID"] = request_id
            return response
        finally:
            _request_local.request_id = None


class SecurityHeadersMiddleware:
    """Add defensive security headers to all HTTP responses."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.setdefault(
            "Permissions-Policy",
            "geolocation=(), microphone=(), camera=()",
        )
        return response
