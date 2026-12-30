"""Global template context processors for CloudVault."""
from __future__ import annotations

from django.conf import settings


def cloudvault_context(request) -> dict:
    """Inject platform-wide metadata, theme preference, and unread notification count."""
    theme = "light"
    unread_notifications = 0

    if hasattr(request, "user") and request.user.is_authenticated:
        prefs = getattr(request.user, "preferences", None)
        if prefs is not None:
            theme = getattr(prefs, "theme", "light")
        try:
            from notifications.models import Notification
            unread_notifications = Notification.objects.filter(
                recipient=request.user, is_read=False
            ).count()
        except Exception:
            unread_notifications = 0

    return {
        "APP_NAME": "CloudVault",
        "APP_VERSION": "1.0.0",
        "CURRENT_THEME": theme,
        "UNREAD_NOTIFICATIONS_COUNT": unread_notifications,
        "MAX_UPLOAD_BYTES": settings.CLOUDVAULT_MAX_UPLOAD_BYTES,
        "DEFAULT_QUOTA_BYTES": settings.CLOUDVAULT_DEFAULT_QUOTA_BYTES,
    }
