"""Core FileService for uploading, downloading, and permission checking."""
from __future__ import annotations

import logging
from pathlib import Path

from django.db import transaction
from django.utils import timezone

from audit.services import AuditService
from core.constants import PERM_DOWNLOAD, PERM_EDIT, PERM_MANAGE, PERM_READ
from core.exceptions import PermissionDeniedError, ResourceNotFoundError
from core.utils import categorize_extension, detect_mime_type
from files.metadata import extract_metadata_for_path
from files.models import FileMetadata, FilePermission, FileRecord
from files.storage_engine import storage_engine
from folders.models import Folder
from folders.services import FolderService
from security.services import SecurityService

logger = logging.getLogger("cloudvault")


class FileService:
    """Service layer for file upload, download, and access verification."""

    PERM_RANK = {PERM_READ: 1, PERM_DOWNLOAD: 2, PERM_EDIT: 3, PERM_MANAGE: 4}

    @staticmethod
    def assert_file_access(user, file_record: FileRecord, required: str = PERM_READ) -> None:
        if user and (user.is_superuser or getattr(user, "role", None) == "admin"):
            return
        if user and file_record.owner_id == user.id:
            return
        if user:
            perm = FilePermission.objects.filter(file=file_record, user=user).first()
            if perm and FileService.PERM_RANK.get(perm.permission, 0) >= FileService.PERM_RANK.get(required, 1):
                return
            if file_record.folder:
                try:
                    FolderService.assert_folder_access(user, file_record.folder, required=required)
                    return
                except PermissionDeniedError:
                    pass
        raise PermissionDeniedError("You do not have permission to access this file.")

    @staticmethod
    @transaction.atomic
    def upload_file(
        *,
        owner,
        uploaded_file,
        folder: Folder | None = None,
        description: str = "",
        ip_address: str | None = None,
    ) -> FileRecord:
        """Validate, quota-check, store, extract metadata, and index a file upload."""
        raw_name = getattr(uploaded_file, "name", "unnamed")
        size_hint = getattr(uploaded_file, "size", 0) or 0

        clean_name = SecurityService.validate_upload_security(
            raw_name, size_hint, ip_address=ip_address, user=owner
        )
        if folder is not None:
            FolderService.assert_folder_access(owner, folder, required=PERM_EDIT)

        # Enforce storage quota if storage app is available
        try:
            from storage.services import StorageService

            StorageService.assert_quota_available(owner, size_hint)
        except ImportError:
            pass

        ext = Path(clean_name).suffix.lower()
        mime_type = detect_mime_type(clean_name)
        category = categorize_extension(ext)

        rel_path, sha256, actual_size = storage_engine.save_stream(owner.id, uploaded_file, ext)

        # Re-check exact byte size against quota
        try:
            from storage.services import StorageService

            StorageService.assert_quota_available(owner, actual_size)
        except ImportError:
            pass

        record = FileRecord.objects.create(
            owner=owner,
            folder=folder,
            name=clean_name,
            extension=ext,
            mime_type=mime_type,
            category=category,
            file_size=actual_size,
            sha256_checksum=sha256,
            storage_path=rel_path,
            description=description,
        )

        # Extract local metadata
        disk_path = storage_engine.resolve_path(rel_path)
        meta_dict = extract_metadata_for_path(disk_path, ext)
        FileMetadata.objects.create(file=record, **meta_dict)

        # Create initial v1 version record
        try:
            from versioning.services import VersionService

            VersionService.record_initial_version(record, owner)
        except ImportError:
            pass

        # Update storage usage & emit quota notifications if needed
        try:
            from storage.services import StorageService

            StorageService.recalculate_user_usage(owner)
        except ImportError:
            pass

        # Index for local FTS search
        try:
            from search.indexer import SearchIndexer

            SearchIndexer.index_file(record)
        except ImportError:
            pass

        # Audit & notification
        AuditService.record_upload(
            user=owner,
            file_id=record.id,
            filename=record.name,
            file_size=record.file_size,
            sha256=record.sha256_checksum,
            ip_address=ip_address,
        )
        try:
            from notifications.services import NotificationService

            NotificationService.notify_file_uploaded(owner, record)
        except ImportError:
            pass

        return record

    @staticmethod
    def upload_multiple(
        *,
        owner,
        uploaded_files: list,
        folder: Folder | None = None,
        ip_address: str | None = None,
    ) -> list[FileRecord]:
        return [
            FileService.upload_file(
                owner=owner,
                uploaded_file=f,
                folder=folder,
                ip_address=ip_address,
            )
            for f in uploaded_files
        ]

    @staticmethod
    def prepare_download(
        user,
        file_record: FileRecord,
        *,
        ip_address: str | None = None,
        via_share_link: bool = False,
    ) -> tuple[Path, FileRecord]:
        """Verify access, resolve safe local path, update counters, and log download."""
        if not via_share_link:
            FileService.assert_file_access(user, file_record, required=PERM_DOWNLOAD)

        disk_path = storage_engine.resolve_path(file_record.storage_path)
        if not disk_path.exists():
            raise ResourceNotFoundError("File content is missing from local storage.")

        file_record.access_count += 1
        file_record.last_accessed_at = timezone.now()
        file_record.save(update_fields=["access_count", "last_accessed_at"])

        AuditService.record_download(
            user=user,
            file_id=file_record.id,
            filename=file_record.name,
            file_size=file_record.file_size,
            ip_address=ip_address,
            via_share_link=via_share_link,
        )
        return disk_path, file_record
