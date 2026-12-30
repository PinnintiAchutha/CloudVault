"""Role-based access control helpers and decorators for CloudVault."""
from __future__ import annotations

from functools import wraps

from django.core.exceptions import PermissionDenied

from core.constants import ROLE_ADMIN, ROLE_AUDITOR, ROLE_EDITOR, ROLE_MANAGER, ROLE_VIEWER

ROLE_HIERARCHY = {
    ROLE_VIEWER: 10,
    ROLE_AUDITOR: 20,
    ROLE_EDITOR: 30,
    ROLE_MANAGER: 40,
    ROLE_ADMIN: 50,
}


def has_role(user, *allowed_roles: str) -> bool:
    """Return True if user is authenticated and holds one of allowed_roles or is superuser."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return getattr(user, "role", None) in allowed_roles


def has_minimum_role(user, minimum_role: str) -> bool:
    """Return True if user's role rank meets or exceeds minimum_role."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    user_rank = ROLE_HIERARCHY.get(getattr(user, "role", ""), 0)
    required_rank = ROLE_HIERARCHY.get(minimum_role, 100)
    return user_rank >= required_rank


def role_required(*allowed_roles: str):
    """View decorator enforcing CloudVault RBAC roles."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not has_role(request.user, *allowed_roles):
                raise PermissionDenied("Insufficient role permissions.")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
