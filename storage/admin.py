"""Admin registration for storage models."""
from django.contrib import admin

from storage.models import StorageAlert, StorageQuota, StorageUsage


@admin.register(StorageQuota)
class StorageQuotaAdmin(admin.ModelAdmin):
    list_display = ("user", "quota_bytes", "warning_threshold_percent", "is_unlimited")


@admin.register(StorageUsage)
class StorageUsageAdmin(admin.ModelAdmin):
    list_display = ("user", "active_bytes", "trash_bytes", "versions_bytes", "file_count")


@admin.register(StorageAlert)
class StorageAlertAdmin(admin.ModelAdmin):
    list_display = ("user", "alert_type", "usage_percent", "is_acknowledged", "created_at")
