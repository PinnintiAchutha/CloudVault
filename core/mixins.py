"""Reusable view and queryset mixins for CloudVault."""
from __future__ import annotations

from core.utils import get_client_ip


class OwnerQuerySetMixin:
    """Filter queryset to objects owned by the authenticated user unless admin."""

    owner_field = "owner"

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser or getattr(user, "role", None) == "admin":
            return qs
        return qs.filter(**{self.owner_field: user})


class RequestMetadataMixin:
    """Helper methods to extract request IP and User-Agent for audit logging."""

    def get_audit_context(self) -> dict[str, str]:
        return {
            "ip_address": get_client_ip(self.request),
            "user_agent": self.request.META.get("HTTP_USER_AGENT", "")[:500],
            "request_id": getattr(self.request, "request_id", ""),
        }
