"""Admin registration for recyclebin models."""
from django.contrib import admin

from recyclebin.models import TrashItem, TrashRetentionPolicy


@admin.register(TrashItem)
class TrashItemAdmin(admin.ModelAdmin):
    list_display = ("item_name", "item_type", "owner", "size_bytes", "scheduled_purge_at", "restored_at")
    list_filter = ("item_type",)


@admin.register(TrashRetentionPolicy)
class TrashRetentionPolicyAdmin(admin.ModelAdmin):
    list_display = ("name", "retention_days", "auto_purge_enabled", "is_active")
