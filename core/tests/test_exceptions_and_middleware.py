"""Tests for core exceptions and middleware."""
from __future__ import annotations

from django.http import HttpResponse

from core.exceptions import (
    ConflictError,
    IntegrityError,
    PermissionDeniedError,
    ResourceNotFoundError,
    SecurityViolationError,
    ShareExpiredError,
    StorageQuotaExceededError,
    cloudvault_exception_handler,
)
from core.middleware import (
    RequestContextMiddleware,
    SecurityHeadersMiddleware,
    get_current_request_id,
)


class TestExceptions:
    def test_exception_handler_formats_cloudvault_errors(self):
        cases = [
            (SecurityViolationError("Blocked"), 403, "security_violation"),
            (PermissionDeniedError("Denied"), 403, "permission_denied"),
            (ResourceNotFoundError("Missing"), 404, "not_found"),
            (StorageQuotaExceededError("Full"), 413, "quota_exceeded"),
            (ConflictError("Duplicate"), 409, "conflict"),
            (IntegrityError("Corrupt"), 422, "integrity_error"),
            (ShareExpiredError("Expired"), 410, "share_expired"),
        ]
        for exc, expected_status, expected_code in cases:
            resp = cloudvault_exception_handler(exc, {})
            assert resp.status_code == expected_status
            assert resp.data["error"] == expected_code


class TestMiddleware:
    def test_request_context_middleware_sets_header(self, rf):
        captured = {}

        def view(request):
            captured["req_id"] = get_current_request_id()
            return HttpResponse("ok")

        mw = RequestContextMiddleware(view)
        req = rf.get("/")
        resp = mw(req)
        assert resp["X-Request-ID"] == captured["req_id"]
        assert get_current_request_id() is None

    def test_security_headers_middleware_adds_headers(self, rf):
        mw = SecurityHeadersMiddleware(lambda req: HttpResponse("ok"))
        resp = mw(rf.get("/"))
        assert resp["X-Content-Type-Options"] == "nosniff"
        assert resp["Referrer-Policy"] == "strict-origin-when-cross-origin"
        assert "Permissions-Policy" in resp
