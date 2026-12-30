"""Version control models: FileVersion and VersionRetentionPolicy."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from core.models import TimeStampedModel
from core.utils import format_bytes
from files.models import FileRecord


class FileVersion(TimeStampedModel):
    """Immutable historical snapshot of a FileRecord."""

    file = models.ForeignKey(
        FileRecord,
        on_delete=models.CASCADE,
        related_name="versions",
    )
    version_number = models.PositiveIntegerField()
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="uploaded_versions",
    )
    file_size = models.BigIntegerField(default=0)
    sha256_checksum = models.CharField(max_length=64, db_index=True)
    storage_path = models.CharField(max_length=512)
    comment = models.CharField(max_length=500, blank=True)
    is_current = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "cv_file_versions"
        ordering = ["-version_number"]
        unique_together = ("file", "version_number")
        indexes = [
            models.Index(fields=["file", "-version_number"]),
        ]

    def __str__(self) -> str:
        return f"{self.file.name} v{self.version_number}"

    @property
    def size_display(self) -> str:
        return format_bytes(self.file_size)


class VersionRetentionPolicy(TimeStampedModel):
    """Configurable version retention policy (max versions and max age)."""

    name = models.CharField(max_length=100, unique=True)
    max_versions_per_file = models.PositiveIntegerField(default=25)
    max_age_days = models.PositiveIntegerField(default=365)
    keep_at_least = models.PositiveIntegerField(default=3)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "cv_version_retention_policies"
        verbose_name_plural = "Version retention policies"

    def __str__(self) -> str:
        return f"{self.name} (max {self.max_versions_per_file})"
