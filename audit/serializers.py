"""DRF serializers for audit logs and history."""
from __future__ import annotations

from rest_framework import serializers

from audit.models import AuditLog, DownloadHistory, LoginHistory, UploadHistory


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor_username",
            "category",
            "action",
            "resource_type",
            "resource_id",
            "resource_name",
            "ip_address",
            "request_id",
            "status",
            "details",
            "created_at",
        ]
        read_only_fields = fields


class DownloadHistorySerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True, default="anonymous")

    class Meta:
        model = DownloadHistory
        fields = ["id", "username", "file_id", "filename", "file_size", "ip_address", "via_share_link", "created_at"]


class UploadHistorySerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True, default="system")

    class Meta:
        model = UploadHistory
        fields = ["id", "username", "file_id", "filename", "file_size", "sha256_checksum", "ip_address", "created_at"]


class LoginHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginHistory
        fields = ["id", "username_attempted", "success", "ip_address", "failure_reason", "created_at"]
