"""User profile, preferences, and activity services."""
from __future__ import annotations

from django.db import transaction

from users.models import UserActivity, UserPreferences, UserProfile


class UserService:
    """Service layer for managing user profile, preferences, and activity."""

    @staticmethod
    @transaction.atomic
    def update_profile(user, data: dict, ip_address: str | None = None) -> UserProfile:
        profile, _ = UserProfile.objects.get_or_create(user=user)
        user_fields = []
        if "first_name" in data:
            user.first_name = data["first_name"]
            user_fields.append("first_name")
        if "last_name" in data:
            user.last_name = data["last_name"]
            user_fields.append("last_name")
        if user_fields:
            user.save(update_fields=user_fields)

        for field in ("department", "job_title", "phone_number", "bio", "avatar_color", "location"):
            if field in data:
                setattr(profile, field, data[field])
        profile.save()

        UserActivity.objects.create(
            user=user,
            action="user.profile_updated",
            target_type="UserProfile",
            target_id=str(profile.id),
            description="Updated user profile details.",
            ip_address=ip_address,
        )
        return profile

    @staticmethod
    def update_preferences(user, data: dict) -> UserPreferences:
        prefs, _ = UserPreferences.objects.get_or_create(user=user)
        for field in (
            "theme",
            "default_view_mode",
            "items_per_page",
            "timezone_name",
            "show_hidden_files",
            "email_digest_enabled",
            "notify_on_share",
            "notify_on_upload",
            "notify_on_quota_warning",
        ):
            if field in data:
                setattr(prefs, field, data[field])
        prefs.save()
        return prefs

    @staticmethod
    def toggle_theme(user) -> str:
        prefs, _ = UserPreferences.objects.get_or_create(user=user)
        prefs.theme = "dark" if prefs.theme == "light" else "light"
        prefs.save(update_fields=["theme", "updated_at"])
        return prefs.theme
