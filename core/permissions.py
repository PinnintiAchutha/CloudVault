"""Shared DRF permission classes for CloudVault."""
from __future__ import annotations

from rest_framework.permissions import BasePermission

from core.constants import ROLE_ADMIN, ROLE_AUDITOR, ROLE_MANAGER


class IsAdminUserRole(BasePermission):
    """Allow access only to authenticated CloudVault administrators."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return bool(user.is_superuser or getattr(user, "role", None) == ROLE_ADMIN)


class IsAdminOrAuditor(BasePermission):
    """Allow access to administrators and compliance auditors."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return bool(
            user.is_superuser
            or getattr(user, "role", None) in (ROLE_ADMIN, ROLE_AUDITOR)
        )


class IsManagerOrAdmin(BasePermission):
    """Allow access to managers and administrators."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return bool(
            user.is_superuser
            or getattr(user, "role", None) in (ROLE_ADMIN, ROLE_MANAGER)
        )


class IsOwnerOrAdmin(BasePermission):
    """Object-level permission allowing only the resource owner or an admin."""

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser or getattr(user, "role", None) == ROLE_ADMIN:
            return True
        owner = getattr(obj, "owner", None) or getattr(obj, "user", None)
        return owner == user
