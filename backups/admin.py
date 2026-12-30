"""Admin registration for backup models."""
from django.contrib import admin

from backups.models import BackupRecord, BackupSchedule, RestoreRecord


@admin.register(BackupRecord)
class BackupRecordAdmin(admin.ModelAdmin):
    list_display = ("name", "backup_type", "status", "size_bytes", "created_at")
    list_filter = ("backup_type", "status")


@admin.register(BackupSchedule)
class BackupScheduleAdmin(admin.ModelAdmin):
    list_display = ("name", "backup_type", "frequency", "retention_count", "is_enabled")


@admin.register(RestoreRecord)
class RestoreRecordAdmin(admin.ModelAdmin):
    list_display = ("backup", "restored_by", "files_restored", "status", "created_at")
