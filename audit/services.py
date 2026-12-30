"""Audit logging services."""
from __future__ import annotations

from audit.models import AuditLog, DownloadHistory, LoginHistory, UploadHistory
from core.middleware import get_current_request_id


class AuditService:
    """Centralized service for recording audit, upload, download, and login events."""

    @staticmethod
    def log_event(
        *,
        category: str,
        action: str,
        actor=None,
        resource_type: str = "",
        resource_id: str = "",
        resource_name: str = "",
        ip_address: str | None = None,
        user_agent: str = "",
        status: str = "success",
        details: dict | None = None,
    ) -> AuditLog:
        actor_obj = actor if (actor and getattr(actor, "is_authenticated", True)) else None
        actor_name = getattr(actor_obj, "username", "") if actor_obj else "anonymous"
        return AuditLog.objects.create(
            actor=actor_obj,
            actor_username=actor_name,
            category=category,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id else "",
            resource_name=resource_name[:255],
            ip_address=ip_address,
            user_agent=(user_agent or "")[:500],
            request_id=get_current_request_id() or "",
            status=status,
            details=details or {},
        )

    @staticmethod
    def record_upload(*, user, file_id, filename: str, file_size: int, sha256: str, ip_address: str | None = None) -> UploadHistory:
        entry = UploadHistory.objects.create(
            user=user,
            file_id=file_id,
            filename=filename,
            file_size=file_size,
            sha256_checksum=sha256,
            ip_address=ip_address,
        )
        AuditService.log_event(
            category=AuditLog.CATEGORY_FILE,
            action="file.uploaded",
            actor=user,
            resource_type="FileRecord",
            resource_id=str(file_id),
            resource_name=filename,
            ip_address=ip_address,
            details={"size": file_size, "sha256": sha256},
        )
        return entry

    @staticmethod
    def record_download(*, user, file_id, filename: str, file_size: int, ip_address: str | None = None, via_share_link: bool = False) -> DownloadHistory:
        entry = DownloadHistory.objects.create(
            user=user if (user and getattr(user, "is_authenticated", False)) else None,
            file_id=file_id,
            filename=filename,
            file_size=file_size,
            ip_address=ip_address,
            via_share_link=via_share_link,
        )
        AuditService.log_event(
            category=AuditLog.CATEGORY_FILE,
            action="file.downloaded",
            actor=user if (user and getattr(user, "is_authenticated", False)) else None,
            resource_type="FileRecord",
            resource_id=str(file_id),
            resource_name=filename,
            ip_address=ip_address,
            details={"size": file_size, "via_share_link": via_share_link},
        )
        return entry

    @staticmethod
    def record_login(*, user=None, username: str, success: bool, ip_address: str | None = None, user_agent: str = "", failure_reason: str = "") -> LoginHistory:
        return LoginHistory.objects.create(
            user=user,
            username_attempted=username,
            success=success,
            ip_address=ip_address,
            user_agent=(user_agent or "")[:500],
            failure_reason=failure_reason,
        )
