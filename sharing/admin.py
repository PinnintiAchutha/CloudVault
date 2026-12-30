"""Admin registration for sharing models."""
from django.contrib import admin

from sharing.models import FileShare, FolderShare, ShareAccessLog


@admin.register(FileShare)
class FileShareAdmin(admin.ModelAdmin):
    list_display = ("file", "shared_by", "shared_with", "permission", "expires_at", "is_revoked")
    list_filter = ("permission", "is_revoked", "is_link_share")


@admin.register(FolderShare)
class FolderShareAdmin(admin.ModelAdmin):
    list_display = ("folder", "shared_by", "shared_with", "permission", "expires_at", "is_revoked")


@admin.register(ShareAccessLog)
class ShareAccessLogAdmin(admin.ModelAdmin):
    list_display = ("file_share", "folder_share", "accessed_by", "action", "created_at")
