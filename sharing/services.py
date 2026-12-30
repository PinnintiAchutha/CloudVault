"""Secure file and folder sharing services."""
from __future__ import annotations

from datetime import timedelta

from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.utils import timezone

from audit.models import AuditLog
from audit.services import AuditService
from core.constants import PERM_DOWNLOAD, PERM_MANAGE, PERM_READ
from core.exceptions import PermissionDeniedError, ResourceNotFoundError, ShareExpiredError, ValidationError
from core.utils import generate_secure_token
from files.models import FilePermission, FileRecord
from files.services import FileService
from folders.models import Folder, FolderPermission
from folders.services import FolderService
from sharing.models import FileShare, FolderShare, ShareAccessLog


class SharingService:
    """Service layer for internal sharing, expiring share links, and revocation."""

    @staticmethod
    @transaction.atomic
    def share_file(
        *,
        shared_by,
        file_record: FileRecord,
        shared_with=None,
        permission: str = PERM_READ,
        is_link_share: bool = False,
        requires_authentication: bool = True,
        link_password: str = "",
        expires_in_hours: int | None = 72,
        max_downloads: int | None = None,
        ip_address: str | None = None,
    ) -> FileShare:
        FileService.assert_file_access(shared_by, file_record, required=PERM_MANAGE)
        if not is_link_share and shared_with is None:
            raise ValidationError("Must specify a recipient user or enable link sharing.")

        expires_at = (
            timezone.now() + timedelta(hours=expires_in_hours)
            if expires_in_hours is not None
            else None
        )
        pwd_hash = make_password(link_password) if link_password else ""

        share = FileShare.objects.create(
            file=file_record,
            shared_by=shared_by,
            shared_with=shared_with,
            permission=permission,
            share_token=generate_secure_token(32),
            is_link_share=is_link_share,
            requires_authentication=requires_authentication,
            password_hash=pwd_hash,
            expires_at=expires_at,
            max_downloads=max_downloads,
        )

        if shared_with is not None:
            FilePermission.objects.update_or_create(
                file=file_record,
                user=shared_with,
                defaults={"permission": permission, "granted_by": shared_by},
            )
            try:
                from notifications.services import NotificationService

                NotificationService.notify_file_shared(shared_by, shared_with, file_record, permission)
            except ImportError:
                pass

        AuditService.log_event(
            category=AuditLog.CATEGORY_SHARE,
            action="share.file_created",
            actor=shared_by,
            resource_type="FileShare",
            resource_id=str(share.id),
            resource_name=file_record.name,
            ip_address=ip_address,
            details={
                "shared_with": shared_with.username if shared_with else None,
                "permission": permission,
                "is_link_share": is_link_share,
                "expires_at": expires_at.isoformat() if expires_at else None,
            },
        )
        return share

    @staticmethod
    @transaction.atomic
    def share_folder(
        *,
        shared_by,
        folder: Folder,
        shared_with=None,
        permission: str = PERM_READ,
        expires_in_hours: int | None = 72,
        ip_address: str | None = None,
    ) -> FolderShare:
        FolderService.assert_folder_access(shared_by, folder, required=PERM_MANAGE)
        expires_at = (
            timezone.now() + timedelta(hours=expires_in_hours)
            if expires_in_hours is not None
            else None
        )
        share = FolderShare.objects.create(
            folder=folder,
            shared_by=shared_by,
            shared_with=shared_with,
            permission=permission,
            share_token=generate_secure_token(32),
            expires_at=expires_at,
        )
        if shared_with is not None:
            FolderPermission.objects.update_or_create(
                folder=folder,
                user=shared_with,
                defaults={"permission": permission, "granted_by": shared_by},
            )

        AuditService.log_event(
            category=AuditLog.CATEGORY_SHARE,
            action="share.folder_created",
            actor=shared_by,
            resource_type="FolderShare",
            resource_id=str(share.id),
            resource_name=folder.name,
            ip_address=ip_address,
            details={"shared_with": shared_with.username if shared_with else None, "permission": permission},
        )
        return share

    @staticmethod
    def validate_file_share_access(
        share_token: str,
        *,
        user=None,
        link_password: str = "",
        require_download: bool = False,
        ip_address: str | None = None,
    ) -> FileShare:
        share = FileShare.objects.select_related("file", "shared_by").filter(share_token=share_token).first()
        if not share:
            raise ResourceNotFoundError("Share link not found.")
        if not share.is_valid:
            raise ShareExpiredError("This share link has expired, been revoked, or reached its download limit.")
        if share.requires_authentication and (not user or not user.is_authenticated):
            raise PermissionDeniedError("Authentication is required to access this shared file.")
        if share.password_hash and not check_password(link_password or "", share.password_hash):
            raise PermissionDeniedError("Invalid share link password.")
        if require_download and share.permission == PERM_READ:
            raise PermissionDeniedError("This share grants read-only access; downloads are disabled.")

        ShareAccessLog.objects.create(
            file_share=share,
            accessed_by=user if (user and getattr(user, "is_authenticated", False)) else None,
            ip_address=ip_address,
            action="download" if require_download else "view",
        )
        if require_download:
            share.download_count += 1
            share.save(update_fields=["download_count", "updated_at"])
        return share

    @staticmethod
    @transaction.atomic
    def revoke_file_share(user, share: FileShare, ip_address: str | None = None) -> FileShare:
        if share.shared_by_id != user.id and not user.is_superuser:
            raise PermissionDeniedError("Only the share creator or an admin can revoke this share.")
        share.is_revoked = True
        share.revoked_at = timezone.now()
        share.save(update_fields=["is_revoked", "revoked_at", "updated_at"])

        if share.shared_with is not None:
            FilePermission.objects.filter(file=share.file, user=share.shared_with).delete()

        AuditService.log_event(
            category=AuditLog.CATEGORY_SHARE,
            action="share.file_revoked",
            actor=user,
            resource_type="FileShare",
            resource_id=str(share.id),
            resource_name=share.file.name,
            ip_address=ip_address,
        )
        return share

    @staticmethod
    @transaction.atomic
    def revoke_folder_share(user, share: FolderShare, ip_address: str | None = None) -> FolderShare:
        if share.shared_by_id != user.id and not user.is_superuser:
            raise PermissionDeniedError("Only the share creator or an admin can revoke this share.")
        share.is_revoked = True
        share.revoked_at = timezone.now()
        share.save(update_fields=["is_revoked", "revoked_at", "updated_at"])
        if share.shared_with is not None:
            FolderPermission.objects.filter(folder=share.folder, user=share.shared_with).delete()
        return share
