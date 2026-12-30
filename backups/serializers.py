"""DRF serializers for backups and recovery reports."""
from __future__ import annotations

from rest_framework import serializers

from backups.models import BackupRecord, BackupSchedule, RestoreRecord


class BackupRecordSerializer(serializers.ModelSerializer):
    size_display = serializers.ReadOnlyField()
    created_by_username = serializers.CharField(
        source="created_by.username", read_only=True, default="system"
    )

    class Meta:
        model = BackupRecord
        fields = [
            "id",
            "name",
            "backup_type",
            "status",
            "size_bytes",
            "size_display",
            "sha256_checksum",
            "file_count",
            "created_by_username",
            "verified_at",
            "created_at",
        ]


class BackupScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = BackupSchedule
        fields = "__all__"


class RestoreRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = RestoreRecord
        fields = "__all__"
