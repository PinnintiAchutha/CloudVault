"""User profile, preferences, and activity history models."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class UserProfile(TimeStampedModel):
    """Extended profile metadata for a CloudVault user."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    department = models.CharField(max_length=120, blank=True)
    job_title = models.CharField(max_length=120, blank=True)
    phone_number = models.CharField(max_length=32, blank=True)
    bio = models.TextField(blank=True, max_length=1000)
    avatar_color = models.CharField(max_length=16, default="#2563eb")
    location = models.CharField(max_length=120, blank=True)

    class Meta:
        db_table = "cv_user_profiles"

    def __str__(self) -> str:
        return f"Profile({self.user.username})"


class UserPreferences(TimeStampedModel):
    """User interface, notification, and file display preferences."""

    THEME_CHOICES = [
        ("light", "Light"),
        ("dark", "Dark"),
    ]
    VIEW_MODE_CHOICES = [
        ("grid", "Grid"),
        ("list", "List"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="preferences",
    )
    theme = models.CharField(max_length=10, choices=THEME_CHOICES, default="light")
    default_view_mode = models.CharField(max_length=10, choices=VIEW_MODE_CHOICES, default="list")
    items_per_page = models.PositiveIntegerField(default=25)
    timezone_name = models.CharField(max_length=64, default="UTC")
    show_hidden_files = models.BooleanField(default=False)
    email_digest_enabled = models.BooleanField(default=True)
    notify_on_share = models.BooleanField(default=True)
    notify_on_upload = models.BooleanField(default=True)
    notify_on_quota_warning = models.BooleanField(default=True)

    class Meta:
        db_table = "cv_user_preferences"

    def __str__(self) -> str:
        return f"Preferences({self.user.username}, theme={self.theme})"


class UserActivity(TimeStampedModel):
    """Records high-level user activity timeline entries."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="activities",
    )
    action = models.CharField(max_length=80, db_index=True)
    target_type = models.CharField(max_length=50, blank=True)
    target_id = models.CharField(max_length=64, blank=True)
    description = models.CharField(max_length=500)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "cv_user_activities"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "action"]),
            models.Index(fields=["user", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.user.username}: {self.action}"
