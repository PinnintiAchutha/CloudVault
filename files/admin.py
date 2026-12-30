"""Admin registration for file models."""
from django.contrib import admin

from files.models import Favorite, FileMetadata, FilePermission, FileRecord, FileTag


@admin.register(FileRecord)
class FileRecordAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "category", "file_size", "current_version_number", "is_deleted", "created_at")
    list_filter = ("category", "is_deleted", "extension")
    search_fields = ("name", "owner__username", "sha256_checksum")


@admin.register(FileMetadata)
class FileMetadataAdmin(admin.ModelAdmin):
    list_display = ("file", "page_count", "word_count", "width", "height")


@admin.register(FilePermission)
class FilePermissionAdmin(admin.ModelAdmin):
    list_display = ("file", "user", "permission", "granted_by")


@admin.register(FileTag)
class FileTagAdmin(admin.ModelAdmin):
    list_display = ("file", "name", "color")


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "file", "created_at")
