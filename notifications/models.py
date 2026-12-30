"""Internal Notification model."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class Notification(TimeStampedModel):
    """In-app notification stored in the local database."""

    TYPE_UPLOAD = "file_upload"
    TYPE_SHARE = "file_share"
    TYPE_UPDATE = "file_update"
    TYPE_QUOTA = "quota_warning"
    TYPE_EXPIRATION = "share_expiration"
    TYPE_TEAM = "team_activity"
    TYPE_SYSTEM = "system"

    TYPE_CHOICES = [
        (TYPE_UPLOAD, "File Upload"),
        (TYPE_SHARE, "File Share"),
        (TYPE_UPDATE, "File Update"),
        (TYPE_QUOTA, "Storage Quota"),
        (TYPE_EXPIRATION, "Share Expiration"),
        (TYPE_TEAM, "Team Activity"),
        (TYPE_SYSTEM, "System"),
    ]

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    notification_type = models.CharField(max_length=32, choices=TYPE_CHOICES, db_index=True)
    title = models.CharField(max_length=200)
    message = models.TextField(max_length=1000)
    action_url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "cv_notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"[{self.notification_type}] {self.title} -> {self.recipient.username}"
