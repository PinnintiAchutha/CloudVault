"""Storage quota, usage analysis, duplicate detection, and optimization services."""
from __future__ import annotations

from django.conf import settings
from django.db.models import Count, Sum

from core.exceptions import StorageQuotaExceededError
from core.utils import format_bytes
from files.models import FileRecord
from folders.models import Folder
from storage.models import StorageAlert, StorageQuota, StorageUsage


class StorageService:
    """Service layer for quotas, usage breakdowns, duplicates, and optimization."""

    @staticmethod
    def get_or_create_quota(user) -> StorageQuota:
        quota, _ = StorageQuota.objects.get_or_create(
            user=user,
            defaults={
                "quota_bytes": settings.CLOUDVAULT_DEFAULT_QUOTA_BYTES,
                "warning_threshold_percent": settings.CLOUDVAULT_QUOTA_WARNING_PERCENT,
            },
        )
        return quota

    @staticmethod
    def recalculate_user_usage(user) -> StorageUsage:
        active_agg = FileRecord.objects.filter(owner=user).aggregate(
            total=Sum("file_size"), count=Count("id")
        )
        trash_agg = FileRecord.all_objects.filter(owner=user, is_deleted=True).aggregate(
            total=Sum("file_size")
        )
        versions_bytes = 0
        try:
            from versioning.models import FileVersion

            ver_agg = FileVersion.objects.filter(file__owner=user).aggregate(
                total=Sum("file_size")
            )
            versions_bytes = int(ver_agg["total"] or 0)
        except ImportError:
            pass

        folder_count = Folder.objects.filter(owner=user).count()
        usage, _ = StorageUsage.objects.update_or_create(
            user=user,
            defaults={
                "active_bytes": int(active_agg["total"] or 0),
                "trash_bytes": int(trash_agg["total"] or 0),
                "versions_bytes": versions_bytes,
                "file_count": int(active_agg["count"] or 0),
                "folder_count": folder_count,
            },
        )
        StorageService.check_and_emit_warning(user, usage)
        return usage

    @staticmethod
    def assert_quota_available(user, incoming_bytes: int) -> None:
        quota = StorageService.get_or_create_quota(user)
        if quota.is_unlimited:
            return
        usage = StorageService.recalculate_user_usage(user)
        if usage.total_bytes + incoming_bytes > quota.quota_bytes:
            raise StorageQuotaExceededError(
                f"Upload ({format_bytes(incoming_bytes)}) exceeds remaining quota "
                f"({format_bytes(max(0, quota.quota_bytes - usage.total_bytes))} available)."
            )

    @staticmethod
    def check_and_emit_warning(user, usage: StorageUsage) -> None:
        quota = StorageService.get_or_create_quota(user)
        if quota.is_unlimited or quota.quota_bytes <= 0:
            return
        pct = (usage.total_bytes / quota.quota_bytes) * 100.0
        if pct >= quota.warning_threshold_percent:
            alert_type = (
                StorageAlert.ALERT_CRITICAL if pct >= 95.0 else StorageAlert.ALERT_WARNING
            )
            msg = f"Storage usage at {pct:.1f}% ({format_bytes(usage.total_bytes)} of {format_bytes(quota.quota_bytes)})."
            if not StorageAlert.objects.filter(
                user=user, alert_type=alert_type, is_acknowledged=False
            ).exists():
                StorageAlert.objects.create(
                    user=user,
                    alert_type=alert_type,
                    usage_percent=round(pct, 2),
                    message=msg,
                )
                try:
                    from notifications.services import NotificationService

                    NotificationService.notify_quota_warning(user, pct, msg)
                except ImportError:
                    pass

    @staticmethod
    def get_storage_summary(user) -> dict:
        quota = StorageService.get_or_create_quota(user)
        usage = StorageService.recalculate_user_usage(user)
        available = max(0, quota.quota_bytes - usage.total_bytes) if not quota.is_unlimited else None
        pct = (
            min(100.0, (usage.total_bytes / quota.quota_bytes) * 100.0)
            if (quota.quota_bytes > 0 and not quota.is_unlimited)
            else 0.0
        )
        return {
            "quota_bytes": quota.quota_bytes,
            "quota_display": "Unlimited" if quota.is_unlimited else format_bytes(quota.quota_bytes),
            "used_bytes": usage.total_bytes,
            "used_display": format_bytes(usage.total_bytes),
            "active_bytes": usage.active_bytes,
            "trash_bytes": usage.trash_bytes,
            "versions_bytes": usage.versions_bytes,
            "available_bytes": available,
            "available_display": "Unlimited" if available is None else format_bytes(available),
            "usage_percent": round(pct, 2),
            "file_count": usage.file_count,
            "folder_count": usage.folder_count,
        }

    @staticmethod
    def breakdown_by_category(user) -> list[dict]:
        rows = (
            FileRecord.objects.filter(owner=user)
            .values("category")
            .annotate(total_bytes=Sum("file_size"), count=Count("id"))
            .order_by("-total_bytes")
        )
        return [
            {
                "category": r["category"],
                "total_bytes": r["total_bytes"] or 0,
                "size_display": format_bytes(r["total_bytes"] or 0),
                "count": r["count"],
            }
            for r in rows
        ]

    @staticmethod
    def detect_large_files(user, threshold_bytes: int | None = None) -> list[FileRecord]:
        limit = (
            threshold_bytes
            if threshold_bytes is not None
            else settings.CLOUDVAULT_LARGE_FILE_THRESHOLD_BYTES
        )
        return list(
            FileRecord.objects.filter(owner=user, file_size__gte=limit).order_by("-file_size")[:50]
        )

    @staticmethod
    def detect_duplicates(user) -> list[dict]:
        """Group active files owned by user that share an identical SHA-256 checksum."""
        dup_hashes = (
            FileRecord.objects.filter(owner=user)
            .values("sha256_checksum")
            .annotate(dup_count=Count("id"), total_bytes=Sum("file_size"))
            .filter(dup_count__gt=1)
            .order_by("-total_bytes")
        )
        results = []
        for entry in dup_hashes:
            files = list(
                FileRecord.objects.filter(
                    owner=user, sha256_checksum=entry["sha256_checksum"]
                ).values("id", "name", "file_size", "folder_id", "created_at")
            )
            reclaimable = (entry["total_bytes"] or 0) - (files[0]["file_size"] if files else 0)
            results.append(
                {
                    "sha256": entry["sha256_checksum"],
                    "count": entry["dup_count"],
                    "reclaimable_bytes": max(0, reclaimable),
                    "reclaimable_display": format_bytes(max(0, reclaimable)),
                    "files": files,
                }
            )
        return results

    @staticmethod
    def optimization_report(user) -> dict:
        summary = StorageService.get_storage_summary(user)
        duplicates = StorageService.detect_duplicates(user)
        large_files = StorageService.detect_large_files(user)
        reclaimable_dup = sum(d["reclaimable_bytes"] for d in duplicates)
        reclaimable_trash = summary["trash_bytes"]
        return {
            "summary": summary,
            "duplicate_groups": len(duplicates),
            "reclaimable_duplicate_bytes": reclaimable_dup,
            "reclaimable_duplicate_display": format_bytes(reclaimable_dup),
            "reclaimable_trash_bytes": reclaimable_trash,
            "reclaimable_trash_display": format_bytes(reclaimable_trash),
            "total_reclaimable_bytes": reclaimable_dup + reclaimable_trash,
            "total_reclaimable_display": format_bytes(reclaimable_dup + reclaimable_trash),
            "large_files_count": len(large_files),
        }
