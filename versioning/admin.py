"""Admin registration for versioning models."""
from django.contrib import admin

from versioning.models import FileVersion, VersionRetentionPolicy


@admin.register(FileVersion)
class FileVersionAdmin(admin.ModelAdmin):
    list_display = ("file", "version_number", "uploaded_by", "file_size", "is_current", "created_at")
    list_filter = ("is_current",)


@admin.register(VersionRetentionPolicy)
class VersionRetentionPolicyAdmin(admin.ModelAdmin):
    list_display = ("name", "max_versions_per_file", "max_age_days", "keep_at_least", "is_active")
