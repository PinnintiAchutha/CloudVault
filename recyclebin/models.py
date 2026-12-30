"""Recycle bin models: TrashItem and TrashRetentionPolicy."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import TimeStampedModel


class TrashRetentionPolicy(TimeStampedModel):
    """Controls automatic purge window and permanent-deletion safeguards."""

    name = models.CharField(max_length=100, unique=True)
    retention_days = models.PositiveIntegerField(default=30)
    auto_purge_enabled = models.BooleanField(default=True)
    require_confirmation_for_permanent_delete = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "cv_trash_retention_policies"
        verbose_name_plural = "Trash retention policies"

    def __str__(self) -> str:
        return f"{self.name} ({self.retention_days} days)"


class TrashItem(TimeStampedModel):
    """Audit and metadata record for every soft-deleted file or folder."""

    ITEM_FILE = "file"
    ITEM_FOLDER = "folder"
    ITEM_CHOICES = [
        (ITEM_FILE, "File"),
        (ITEM_FOLDER, "Folder"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="trash_items",
    )
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="performed_deletions",
    )
    item_type = models.CharField(max_length=16, choices=ITEM_CHOICES, db_index=True)
    item_id = models.UUIDField(db_index=True)
    item_name = models.CharField(max_length=255)
    original_folder_id = models.UUIDField(null=True, blank=True)
    size_bytes = models.BigIntegerField(default=0)
    scheduled_purge_at = models.DateTimeField(db_index=True)
    restored_at = models.DateTimeField(null=True, blank=True)
    permanently_deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "cv_trash_items"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["owner", "restored_at", "permanently_deleted_at"]),
        ]

    @property
    def is_in_trash(self) -> bool:
        return self.restored_at is None and self.permanently_deleted_at is None

    @property
    def is_ready_for_purge(self) -> bool:
        return self.is_in_trash and self.scheduled_purge_at <= timezone.now()

    def __str__(self) -> str:
        return f"Trash({self.item_type}: {self.item_name})"
