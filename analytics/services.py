"""Analytics services for storage consumption, folder breakdown, and activity trends."""
from __future__ import annotations

from datetime import timedelta

from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from audit.models import DownloadHistory, UploadHistory
from core.utils import format_bytes
from files.models import FileRecord
from folders.models import Folder
from folders.services import FolderService
from storage.services import StorageService


class AnalyticsService:
    """Computes Chart.js-ready analytics datasets for CloudVault dashboards."""

    @staticmethod
    def storage_by_folder(user, limit: int = 10) -> list[dict]:
        root_folders = Folder.objects.filter(owner=user, parent__isnull=True).order_by("name")
        items = []
        for f in root_folders:
            size = FolderService.calculate_folder_size(f)
            items.append({
                "id": str(f.id),
                "name": f.name,
                "size_bytes": size,
                "size_display": format_bytes(size),
                "color": f.color,
            })
        root_files_size = (
            FileRecord.objects.filter(owner=user, folder__isnull=True).aggregate(
                total=Sum("file_size")
            )["total"]
            or 0
        )
        if root_files_size > 0:
            items.append({
                "id": "root",
                "name": "Root (Unfiled)",
                "size_bytes": int(root_files_size),
                "size_display": format_bytes(root_files_size),
                "color": "#64748b",
            })
        items.sort(key=lambda x: x["size_bytes"], reverse=True)
        return items[:limit]

    @staticmethod
    def activity_trend(user, days: int = 14) -> dict:
        since = timezone.now() - timedelta(days=days)
        uploads = (
            UploadHistory.objects.filter(user=user, created_at__gte=since)
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(count=Count("id"), bytes=Sum("file_size"))
            .order_by("day")
        )
        downloads = (
            DownloadHistory.objects.filter(user=user, created_at__gte=since)
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(count=Count("id"), bytes=Sum("file_size"))
            .order_by("day")
        )
        upload_map = {str(u["day"]): u["count"] for u in uploads}
        download_map = {str(d["day"]): d["count"] for d in downloads}
        labels = [
            (timezone.now().date() - timedelta(days=i)).isoformat()
            for i in range(days - 1, -1, -1)
        ]
        return {
            "labels": labels,
            "uploads": [upload_map.get(lbl, 0) for lbl in labels],
            "downloads": [download_map.get(lbl, 0) for lbl in labels],
        }

    @staticmethod
    def full_analytics_payload(user) -> dict:
        return {
            "summary": StorageService.get_storage_summary(user),
            "by_category": StorageService.breakdown_by_category(user),
            "by_folder": AnalyticsService.storage_by_folder(user),
            "activity_trend": AnalyticsService.activity_trend(user, days=14),
            "optimization": StorageService.optimization_report(user),
        }
