"""Sharing models: FileShare, FolderShare, and ShareAccessLog."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.constants import PERM_READ, PERMISSION_CHOICES
from core.models import TimeStampedModel
from files.models import FileRecord
from folders.models import Folder


class FileShare(TimeStampedModel):
    """Controlled internal or token-protected local share on a FileRecord."""

    file = models.ForeignKey(FileRecord, on_delete=models.CASCADE, related_name="shares")
    shared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_file_shares",
    )
    shared_with = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="received_file_shares",
    )
    permission = models.CharField(max_length=20, choices=PERMISSION_CHOICES, default=PERM_READ)
    share_token = models.CharField(max_length=128, unique=True, db_index=True)
    is_link_share = models.BooleanField(default=False)
    requires_authentication = models.BooleanField(default=True)
    password_hash = models.CharField(max_length=255, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True)
    max_downloads = models.PositiveIntegerField(null=True, blank=True)
    download_count = models.PositiveIntegerField(default=0)
    is_revoked = models.BooleanField(default=False, db_index=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "cv_file_shares"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["shared_with", "is_revoked"]),
            models.Index(fields=["share_token", "is_revoked"]),
        ]

    @property
    def is_expired(self) -> bool:
        return bool(self.expires_at and self.expires_at <= timezone.now())

    @property
    def is_valid(self) -> bool:
        if self.is_revoked or self.is_expired:
            return False
        if self.max_downloads is not None and self.download_count >= self.max_downloads:
            return False
        return True

    def __str__(self) -> str:
        target = self.shared_with.username if self.shared_with else "TokenLink"
        return f"Share({self.file.name} -> {target}, {self.permission})"


class FolderShare(TimeStampedModel):
    """Controlled internal or token-protected share on a Folder."""

    folder = models.ForeignKey(Folder, on_delete=models.CASCADE, related_name="shares")
    shared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_folder_shares",
    )
    shared_with = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="received_folder_shares",
    )
    permission = models.CharField(max_length=20, choices=PERMISSION_CHOICES, default=PERM_READ)
    share_token = models.CharField(max_length=128, unique=True, db_index=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_revoked = models.BooleanField(default=False, db_index=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "cv_folder_shares"
        ordering = ["-created_at"]

    @property
    def is_expired(self) -> bool:
        return bool(self.expires_at and self.expires_at <= timezone.now())

    @property
    def is_valid(self) -> bool:
        return not self.is_revoked and not self.is_expired


class ShareAccessLog(TimeStampedModel):
    """Tracks every access or download via a FileShare or FolderShare."""

    file_share = models.ForeignKey(
        FileShare, on_delete=models.CASCADE, null=True, blank=True, related_name="access_logs"
    )
    folder_share = models.ForeignKey(
        FolderShare, on_delete=models.CASCADE, null=True, blank=True, related_name="access_logs"
    )
    accessed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    action = models.CharField(max_length=50, default="view")

    class Meta:
        db_table = "cv_share_access_logs"
        ordering = ["-created_at"]
