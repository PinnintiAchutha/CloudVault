"""File models: FileRecord, FileMetadata, FilePermission, FileTag, Favorite."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from core.constants import PERM_READ, PERMISSION_CHOICES
from core.models import SoftDeleteModel, TimeStampedModel
from core.utils import format_bytes
from folders.models import Folder


class FileRecord(SoftDeleteModel):
    """Database metadata record for a file stored in controlled local storage."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="files",
    )
    folder = models.ForeignKey(
        Folder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="files",
    )
    name = models.CharField(max_length=255, db_index=True)
    extension = models.CharField(max_length=32, blank=True, db_index=True)
    mime_type = models.CharField(max_length=128, default="application/octet-stream")
    category = models.CharField(max_length=32, default="other", db_index=True)
    file_size = models.BigIntegerField(default=0, db_index=True)
    sha256_checksum = models.CharField(max_length=64, db_index=True)
    storage_path = models.CharField(max_length=512)
    current_version_number = models.PositiveIntegerField(default=1)
    access_count = models.PositiveIntegerField(default=0, db_index=True)
    last_accessed_at = models.DateTimeField(null=True, blank=True, db_index=True)
    description = models.TextField(blank=True, max_length=1000)

    class Meta:
        db_table = "cv_files"
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["owner", "folder", "is_deleted"]),
            models.Index(fields=["owner", "extension"]),
            models.Index(fields=["sha256_checksum"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.size_display})"

    @property
    def size_display(self) -> str:
        return format_bytes(self.file_size)


class FileMetadata(TimeStampedModel):
    """Extracted document/image/spreadsheet metadata for a FileRecord."""

    file = models.OneToOneField(
        FileRecord,
        on_delete=models.CASCADE,
        related_name="extracted_metadata",
    )
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    page_count = models.PositiveIntegerField(null=True, blank=True)
    word_count = models.PositiveIntegerField(null=True, blank=True)
    sheet_count = models.PositiveIntegerField(null=True, blank=True)
    row_count = models.PositiveIntegerField(null=True, blank=True)
    encoding = models.CharField(max_length=32, blank=True)
    author = models.CharField(max_length=255, blank=True)
    title = models.CharField(max_length=255, blank=True)
    extra = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "cv_file_metadata"

    def __str__(self) -> str:
        return f"Metadata({self.file.name})"


class FilePermission(TimeStampedModel):
    """Per-user permission grant on a specific FileRecord."""

    file = models.ForeignKey(FileRecord, on_delete=models.CASCADE, related_name="permissions")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="file_permissions",
    )
    permission = models.CharField(max_length=20, choices=PERMISSION_CHOICES, default=PERM_READ)
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="granted_file_permissions",
    )

    class Meta:
        db_table = "cv_file_permissions"
        unique_together = ("file", "user")

    def __str__(self) -> str:
        return f"{self.file.name} -> {self.user.username} ({self.permission})"


class FileTag(TimeStampedModel):
    """User-defined tags attached to files for organization and search."""

    file = models.ForeignKey(FileRecord, on_delete=models.CASCADE, related_name="tags")
    name = models.CharField(max_length=64, db_index=True)
    color = models.CharField(max_length=16, default="#6366f1")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )

    class Meta:
        db_table = "cv_file_tags"
        unique_together = ("file", "name")

    def __str__(self) -> str:
        return f"#{self.name}"


class Favorite(TimeStampedModel):
    """User-favorited files."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    file = models.ForeignKey(
        FileRecord,
        on_delete=models.CASCADE,
        related_name="favorited_by",
    )

    class Meta:
        db_table = "cv_favorites"
        unique_together = ("user", "file")

    def __str__(self) -> str:
        return f"Favorite({self.user.username}, {self.file.name})"
