"""Storage models: StorageQuota, StorageUsage, and StorageAlert."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from core.models import TimeStampedModel
from core.utils import format_bytes


class StorageQuota(TimeStampedModel):
    """Per-user storage quota configuration."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="storage_quota",
    )
    quota_bytes = models.BigIntegerField(default=5 * 1024 * 1024 * 1024)
    warning_threshold_percent = models.FloatField(default=80.0)
    is_unlimited = models.BooleanField(default=False)

    class Meta:
        db_table = "cv_storage_quotas"

    def __str__(self) -> str:
        return f"Quota({self.user.username}: {format_bytes(self.quota_bytes)})"


class StorageUsage(TimeStampedModel):
    """Cached per-user storage consumption metrics."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="storage_usage",
    )
    active_bytes = models.BigIntegerField(default=0)
    trash_bytes = models.BigIntegerField(default=0)
    versions_bytes = models.BigIntegerField(default=0)
    file_count = models.PositiveIntegerField(default=0)
    folder_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "cv_storage_usage"

    @property
    def total_bytes(self) -> int:
        return self.active_bytes + self.trash_bytes + self.versions_bytes

    def __str__(self) -> str:
        return f"Usage({self.user.username}: {format_bytes(self.total_bytes)})"


class StorageAlert(TimeStampedModel):
    """Tracks storage quota warning and limit-exceeded alerts."""

    ALERT_WARNING = "warning"
    ALERT_CRITICAL = "critical"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="storage_alerts",
    )
    alert_type = models.CharField(max_length=20, default=ALERT_WARNING)
    usage_percent = models.FloatField(default=0.0)
    message = models.CharField(max_length=255)
    is_acknowledged = models.BooleanField(default=False)

    class Meta:
        db_table = "cv_storage_alerts"
        ordering = ["-created_at"]
