"""DRF serializers for storage quotas, usage, and alerts."""
from __future__ import annotations

from rest_framework import serializers

from storage.models import StorageAlert, StorageQuota, StorageUsage


class StorageQuotaSerializer(serializers.ModelSerializer):
    class Meta:
        model = StorageQuota
        fields = ["id", "quota_bytes", "warning_threshold_percent", "is_unlimited", "updated_at"]


class StorageUsageSerializer(serializers.ModelSerializer):
    total_bytes = serializers.ReadOnlyField()

    class Meta:
        model = StorageUsage
        fields = ["active_bytes", "trash_bytes", "versions_bytes", "total_bytes", "file_count", "folder_count"]


class StorageAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = StorageAlert
        fields = ["id", "alert_type", "usage_percent", "message", "is_acknowledged", "created_at"]
