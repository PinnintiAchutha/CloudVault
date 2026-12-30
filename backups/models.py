"""Backup and recovery models: BackupRecord, BackupSchedule, RestoreRecord."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from core.models import TimeStampedModel
from core.utils import format_bytes


class BackupRecord(TimeStampedModel):
    """Tracks a local database + file storage backup archive."""

    TYPE_FULL = "full"
    TYPE_DATABASE = "database"
    TYPE_FILES = "files"

    STATUS_PENDING = "pending"
    STATUS_COMPLETED = "completed"
    STATUS_VERIFIED = "verified"
    STATUS_FAILED = "failed"

    BACKUP_TYPES = [
        (TYPE_FULL, "Full System Backup"),
        (TYPE_DATABASE, "Database Only"),
        (TYPE_FILES, "Files Only"),
    ]
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_VERIFIED, "Verified"),
        (STATUS_FAILED, "Failed"),
    ]

    name = models.CharField(max_length=200)
    backup_type = models.CharField(max_length=20, choices=BACKUP_TYPES, default=TYPE_FULL)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    archive_path = models.CharField(max_length=512, blank=True)
    size_bytes = models.BigIntegerField(default=0)
    sha256_checksum = models.CharField(max_length=64, blank=True)
    file_count = models.PositiveIntegerField(default=0)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = "cv_backup_records"
        ordering = ["-created_at"]

    @property
    def size_display(self) -> str:
        return format_bytes(self.size_bytes)

    def __str__(self) -> str:
        return f"Backup({self.name}, {self.status})"


class BackupSchedule(TimeStampedModel):
    """Local recurring backup schedule configuration."""

    FREQUENCY_DAILY = "daily"
    FREQUENCY_WEEKLY = "weekly"
    FREQUENCY_MANUAL = "manual"

    FREQUENCY_CHOICES = [
        (FREQUENCY_DAILY, "Daily"),
        (FREQUENCY_WEEKLY, "Weekly"),
        (FREQUENCY_MANUAL, "Manual Only"),
    ]

    name = models.CharField(max_length=120, unique=True)
    backup_type = models.CharField(max_length=20, choices=BackupRecord.BACKUP_TYPES, default=BackupRecord.TYPE_FULL)
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default=FREQUENCY_DAILY)
    retention_count = models.PositiveIntegerField(default=7)
    is_enabled = models.BooleanField(default=True)
    last_run_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "cv_backup_schedules"


class RestoreRecord(TimeStampedModel):
    """Audit and recovery report for a backup restore operation."""

    backup = models.ForeignKey(BackupRecord, on_delete=models.CASCADE, related_name="restores")
    restored_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )
    staging_path = models.CharField(max_length=512)
    files_restored = models.PositiveIntegerField(default=0)
    db_restored = models.BooleanField(default=False)
    status = models.CharField(max_length=20, default="completed")
    report = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "cv_restore_records"
        ordering = ["-created_at"]
