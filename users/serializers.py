"""DRF serializers for user profile, preferences, and activity."""
from __future__ import annotations

from rest_framework import serializers

from users.models import UserActivity, UserPreferences, UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", required=False, allow_blank=True)
    last_name = serializers.CharField(source="user.last_name", required=False, allow_blank=True)

    class Meta:
        model = UserProfile
        fields = [
            "username",
            "email",
            "first_name",
            "last_name",
            "department",
            "job_title",
            "phone_number",
            "bio",
            "avatar_color",
            "location",
            "updated_at",
        ]


class UserPreferencesSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserPreferences
        fields = [
            "theme",
            "default_view_mode",
            "items_per_page",
            "timezone_name",
            "show_hidden_files",
            "email_digest_enabled",
            "notify_on_share",
            "notify_on_upload",
            "notify_on_quota_warning",
        ]


class UserActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = UserActivity
        fields = [
            "id",
            "action",
            "target_type",
            "target_id",
            "description",
            "ip_address",
            "metadata",
            "created_at",
        ]
        read_only_fields = fields
