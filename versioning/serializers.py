"""DRF serializers for file versions."""
from __future__ import annotations

from rest_framework import serializers

from versioning.models import FileVersion


class FileVersionSerializer(serializers.ModelSerializer):
    uploaded_by_username = serializers.CharField(
        source="uploaded_by.username", read_only=True, default="system"
    )
    size_display = serializers.ReadOnlyField()

    class Meta:
        model = FileVersion
        fields = [
            "id",
            "version_number",
            "uploaded_by_username",
            "file_size",
            "size_display",
            "sha256_checksum",
            "comment",
            "is_current",
            "created_at",
        ]
