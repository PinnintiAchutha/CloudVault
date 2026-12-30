"""Administration services for system health, user/quota management, and global stats."""
from __future__ import annotations

import shutil

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Sum

from audit.models import AuditLog
from audit.services import AuditService
from core.utils import format_bytes
from files.models import FileRecord
from folders.models import Folder
from sharing.models import FileShare, FolderShare
from storage.models import StorageQuota

User = get_user_model()


class AdminDashboardService:
    """Provides system-wide metrics, user quota management, and health checks."""

    @staticmethod
    def get_system_overview() -> dict:
        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        total_files = FileRecord.objects.count()
        total_folders = Folder.objects.count()
        total_file_bytes = FileRecord.objects.aggregate(total=Sum("file_size"))["total"] or 0
        active_shares = (
            FileShare.objects.filter(is_revoked=False).count()
            + FolderShare.objects.filter(is_revoked=False).count()
        )
        disk = shutil.disk_usage(settings.MEDIA_STORAGE_ROOT)

        return {
            "users": {"total": total_users, "active": active_users},
            "files": {
                "total": total_files,
                "total_bytes": int(total_file_bytes),
                "total_display": format_bytes(total_file_bytes),
            },
            "folders": {"total": total_folders},
            "sharing": {"active_shares": active_shares},
            "disk": {
                "total_bytes": disk.total,
                "used_bytes": disk.used,
                "free_bytes": disk.free,
                "free_display": format_bytes(disk.free),
                "percent_used": round((disk.used / disk.total) * 100.0, 2) if disk.total else 0.0,
            },
        }

    @staticmethod
    def update_user_quota(admin_user, target_user, quota_bytes: int, is_unlimited: bool = False) -> StorageQuota:
        quota, _ = StorageQuota.objects.update_or_create(
            user=target_user,
            defaults={"quota_bytes": quota_bytes, "is_unlimited": is_unlimited},
        )
        AuditService.log_event(
            category=AuditLog.CATEGORY_ADMIN,
            action="admin.quota_updated",
            actor=admin_user,
            resource_type="StorageQuota",
            resource_id=str(target_user.id),
            resource_name=target_user.username,
            details={"quota_bytes": quota_bytes, "is_unlimited": is_unlimited},
        )
        return quota

    @staticmethod
    def set_user_active_status(admin_user, target_user, is_active: bool) -> None:
        target_user.is_active = is_active
        target_user.save(update_fields=["is_active"])
        AuditService.log_event(
            category=AuditLog.CATEGORY_ADMIN,
            action="admin.user_status_changed",
            actor=admin_user,
            resource_type="User",
            resource_id=str(target_user.id),
            resource_name=target_user.username,
            details={"is_active": is_active},
        )

    @staticmethod
    def set_user_role(admin_user, target_user, role: str) -> None:
        target_user.role = role
        target_user.save(update_fields=["role"])
        AuditService.log_event(
            category=AuditLog.CATEGORY_ADMIN,
            action="admin.user_role_changed",
            actor=admin_user,
            resource_type="User",
            resource_id=str(target_user.id),
            resource_name=target_user.username,
            details={"role": role},
        )
