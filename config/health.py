"""System health check endpoints for CloudVault."""
from __future__ import annotations

import shutil
from datetime import datetime, timezone

from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.views import View


class HealthCheckView(View):
    """Verify database connectivity, local storage directories, and disk space."""

    def get(self, request, *args, **kwargs):
        db_ok = True
        db_error = None
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception as exc:  # pragma: no cover
            db_ok = False
            db_error = str(exc)

        storage_ok = settings.MEDIA_STORAGE_ROOT.exists() and settings.BACKUPS_STORAGE_ROOT.exists()
        disk = shutil.disk_usage(settings.MEDIA_STORAGE_ROOT)

        status_code = 200 if (db_ok and storage_ok) else 503
        payload = {
            "status": "healthy" if status_code == 200 else "degraded",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "database": {"connected": db_ok, "error": db_error},
            "storage": {
                "media_root_exists": settings.MEDIA_STORAGE_ROOT.exists(),
                "backups_root_exists": settings.BACKUPS_STORAGE_ROOT.exists(),
                "disk_total_bytes": disk.total,
                "disk_used_bytes": disk.used,
                "disk_free_bytes": disk.free,
            },
            "external_api_keys_required": False,
        }
        return JsonResponse(payload, status=status_code)
