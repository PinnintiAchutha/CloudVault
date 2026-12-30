"""DRF serializers for FileRecord, FileMetadata, FileTag, and FilePermission."""
from __future__ import annotations

from rest_framework import serializers

from files.models import FileMetadata, FilePermission, FileRecord, FileTag


class FileMetadataSerializer(serializers.ModelSerializer):
    class Meta:
        model = FileMetadata
        fields = [
            "width",
            "height",
            "page_count",
            "word_count",
            "sheet_count",
            "row_count",
            "encoding",
            "author",
            "title",
            "extra",
        ]


class FileTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = FileTag
        fields = ["id", "name", "color", "created_at"]


class FileRecordSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source="owner.username", read_only=True)
    size_display = serializers.ReadOnlyField()
    extracted_metadata = FileMetadataSerializer(read_only=True)
    tags = FileTagSerializer(many=True, read_only=True)

    class Meta:
        model = FileRecord
        fields = [
            "id",
            "name",
            "extension",
            "mime_type",
            "category",
            "file_size",
            "size_display",
            "sha256_checksum",
            "folder",
            "owner_username",
            "current_version_number",
            "access_count",
            "last_accessed_at",
            "description",
            "extracted_metadata",
            "tags",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class FilePermissionSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = FilePermission
        fields = ["id", "file", "user", "username", "permission", "created_at"]
