"""Custom exceptions and DRF exception handler for CloudVault."""
from __future__ import annotations

import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("cloudvault")


class CloudVaultError(Exception):
    """Base exception for all CloudVault domain errors."""

    default_message = "An unexpected CloudVault error occurred."
    status_code = status.HTTP_400_BAD_REQUEST
    error_code = "cloudvault_error"

    def __init__(self, message: str | None = None, code: str | None = None) -> None:
        self.message = message or self.default_message
        if code:
            self.error_code = code
        super().__init__(self.message)


class ValidationError(CloudVaultError):
    """Raised when input or file validation fails."""

    default_message = "Validation failed."
    status_code = status.HTTP_400_BAD_REQUEST
    error_code = "validation_error"


class SecurityViolationError(CloudVaultError):
    """Raised when a security policy or path traversal check is violated."""

    default_message = "Security policy violation detected."
    status_code = status.HTTP_403_FORBIDDEN
    error_code = "security_violation"


class PermissionDeniedError(CloudVaultError):
    """Raised when a user lacks permission for the requested resource."""

    default_message = "You do not have permission to perform this action."
    status_code = status.HTTP_403_FORBIDDEN
    error_code = "permission_denied"


class ResourceNotFoundError(CloudVaultError):
    """Raised when a requested file, folder, or entity does not exist."""

    default_message = "The requested resource was not found."
    status_code = status.HTTP_404_NOT_FOUND
    error_code = "not_found"


class StorageQuotaExceededError(CloudVaultError):
    """Raised when an upload or copy would exceed the user's storage quota."""

    default_message = "Storage quota exceeded. Free up space or request a quota increase."
    status_code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
    error_code = "quota_exceeded"


class ConflictError(CloudVaultError):
    """Raised when an operation conflicts with existing state (e.g., duplicate folder name)."""

    default_message = "Resource conflict."
    status_code = status.HTTP_409_CONFLICT
    error_code = "conflict"


class IntegrityError(CloudVaultError):
    """Raised when a file or backup fails SHA-256 integrity verification."""

    default_message = "File integrity verification failed."
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    error_code = "integrity_error"


class ShareExpiredError(CloudVaultError):
    """Raised when accessing an expired or revoked share link."""

    default_message = "This share link has expired or been revoked."
    status_code = status.HTTP_410_GONE
    error_code = "share_expired"


def cloudvault_exception_handler(exc, context):
    """Convert CloudVaultError instances into structured DRF JSON responses."""
    if isinstance(exc, CloudVaultError):
        logger.warning("CloudVaultError [%s]: %s", exc.error_code, exc.message)
        return Response(
            {
                "error": exc.error_code,
                "detail": exc.message,
            },
            status=exc.status_code,
        )

    response = exception_handler(exc, context)
    if response is not None and isinstance(response.data, dict) and "detail" not in response.data:
        response.data = {"error": "request_error", "detail": response.data}
    return response
