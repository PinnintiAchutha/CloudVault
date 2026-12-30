"""Admin registration for audit models."""
from django.contrib import admin

from audit.models import AuditLog, DownloadHistory, LoginHistory, UploadHistory


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("category", "action", "actor_username", "resource_name", "status", "created_at")
    list_filter = ("category", "status")
    search_fields = ("action", "actor_username", "resource_name")


@admin.register(DownloadHistory)
class DownloadHistoryAdmin(admin.ModelAdmin):
    list_display = ("filename", "user", "file_size", "via_share_link", "created_at")


@admin.register(UploadHistory)
class UploadHistoryAdmin(admin.ModelAdmin):
    list_display = ("filename", "user", "file_size", "sha256_checksum", "created_at")


@admin.register(LoginHistory)
class LoginHistoryAdmin(admin.ModelAdmin):
    list_display = ("username_attempted", "success", "ip_address", "created_at")
    list_filter = ("success",)
