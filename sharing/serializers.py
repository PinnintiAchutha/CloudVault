"""DRF serializers for file and folder sharing."""
from __future__ import annotations

from rest_framework import serializers

from sharing.models import FileShare, FolderShare, ShareAccessLog


class FileShareSerializer(serializers.ModelSerializer):
    file_name = serializers.CharField(source="file.name", read_only=True)
    shared_by_username = serializers.CharField(source="shared_by.username", read_only=True)
    shared_with_username = serializers.CharField(
        source="shared_with.username", read_only=True, default=None
    )
    is_valid = serializers.ReadOnlyField()

    class Meta:
        model = FileShare
        fields = [
            "id",
            "file",
            "file_name",
            "shared_by_username",
            "shared_with",
            "shared_with_username",
            "permission",
            "share_token",
            "is_link_share",
            "requires_authentication",
            "expires_at",
            "max_downloads",
            "download_count",
            "is_revoked",
            "is_valid",
            "created_at",
        ]
        read_only_fields = ["id", "share_token", "download_count", "is_revoked", "created_at"]


class FolderShareSerializer(serializers.ModelSerializer):
    folder_name = serializers.CharField(source="folder.name", read_only=True)
    shared_by_username = serializers.CharField(source="shared_by.username", read_only=True)
    shared_with_username = serializers.CharField(
        source="shared_with.username", read_only=True, default=None
    )
    is_valid = serializers.ReadOnlyField()

    class Meta:
        model = FolderShare
        fields = [
            "id",
            "folder",
            "folder_name",
            "shared_by_username",
            "shared_with",
            "shared_with_username",
            "permission",
            "share_token",
            "expires_at",
            "is_revoked",
            "is_valid",
            "created_at",
        ]


class ShareAccessLogSerializer(serializers.ModelSerializer):
    accessed_by_username = serializers.CharField(
        source="accessed_by.username", read_only=True, default="anonymous"
    )

    class Meta:
        model = ShareAccessLog
        fields = ["id", "accessed_by_username", "ip_address", "action", "created_at"]
