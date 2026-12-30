"""Audit models: AuditLog, DownloadHistory, UploadHistory, LoginHistory."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class AuditLog(TimeStampedModel):
    """Immutable compliance audit trail for all system actions."""

    CATEGORY_AUTH = "auth"
    CATEGORY_FILE = "file"
    CATEGORY_FOLDER = "folder"
    CATEGORY_SHARE = "share"
    CATEGORY_PERMISSION = "permission"
    CATEGORY_BACKUP = "backup"
    CATEGORY_ADMIN = "admin"
    CATEGORY_SECURITY = "security"

    CATEGORY_CHOICES = [
        (CATEGORY_AUTH, "Authentication"),
        (CATEGORY_FILE, "File"),
        (CATEGORY_FOLDER, "Folder"),
        (CATEGORY_SHARE, "Sharing"),
        (CATEGORY_PERMISSION, "Permissions"),
        (CATEGORY_BACKUP, "Backup & Recovery"),
        (CATEGORY_ADMIN, "Administration"),
        (CATEGORY_SECURITY, "Security"),
    ]

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    actor_username = models.CharField(max_length=150, blank=True)
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, db_index=True)
    action = models.CharField(max_length=100, db_index=True)
    resource_type = models.CharField(max_length=64, blank=True)
    resource_id = models.CharField(max_length=64, blank=True, db_index=True)
    resource_name = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    request_id = models.CharField(max_length=64, blank=True)
    status = models.CharField(max_length=20, default="success")
    details = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "cv_audit_logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category", "-created_at"]),
            models.Index(fields=["actor", "-created_at"]),
            models.Index(fields=["action", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"[{self.category}] {self.action} by {self.actor_username or 'system'}"


class DownloadHistory(TimeStampedModel):
    """Tracks every file download event."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="download_history",
    )
    file_id = models.UUIDField(db_index=True)
    filename = models.CharField(max_length=255)
    file_size = models.BigIntegerField(default=0)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    via_share_link = models.BooleanField(default=False)

    class Meta:
        db_table = "cv_download_history"
        ordering = ["-created_at"]


class UploadHistory(TimeStampedModel):
    """Tracks every file upload event."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="upload_history",
    )
    file_id = models.UUIDField(db_index=True)
    filename = models.CharField(max_length=255)
    file_size = models.BigIntegerField(default=0)
    sha256_checksum = models.CharField(max_length=64)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "cv_upload_history"
        ordering = ["-created_at"]


class LoginHistory(TimeStampedModel):
    """Tracks successful and failed authentication attempts."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="login_history",
    )
    username_attempted = models.CharField(max_length=150, db_index=True)
    success = models.BooleanField(default=True, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    failure_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "cv_login_history"
        ordering = ["-created_at"]
