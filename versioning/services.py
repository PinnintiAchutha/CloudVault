"""File version control services: upload new version, hash deduplication, restore, compare, prune."""
from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.db import transaction

from audit.models import AuditLog
from audit.services import AuditService
from core.constants import PERM_DOWNLOAD, PERM_EDIT, PERM_READ
from core.exceptions import ConflictError, ResourceNotFoundError, ValidationError
from core.utils import compute_sha256_stream, format_bytes
from files.models import FileRecord
from files.services import FileService
from files.storage_engine import storage_engine
from security.services import SecurityService
from versioning.models import FileVersion, VersionRetentionPolicy


class VersionService:
    """Service layer for file version history, comparison, and restoration."""

    @staticmethod
    def record_initial_version(file_record: FileRecord, user) -> FileVersion:
        return FileVersion.objects.create(
            file=file_record,
            version_number=1,
            uploaded_by=user,
            file_size=file_record.file_size,
            sha256_checksum=file_record.sha256_checksum,
            storage_path=file_record.storage_path,
            comment="Initial upload",
            is_current=True,
        )

    @staticmethod
    @transaction.atomic
    def upload_new_version(
        *,
        user,
        file_record: FileRecord,
        uploaded_file,
        comment: str = "",
        ip_address: str | None = None,
    ) -> FileVersion:
        FileService.assert_file_access(user, file_record, required=PERM_EDIT)

        raw_name = getattr(uploaded_file, "name", file_record.name)
        size_hint = getattr(uploaded_file, "size", 0) or 0
        SecurityService.validate_upload_security(raw_name, size_hint, ip_address=ip_address, user=user)

        incoming_hash, actual_size = compute_sha256_stream(uploaded_file)
        if incoming_hash == file_record.sha256_checksum:
            raise ConflictError(
                "Uploaded content is identical to the current version (matching SHA-256 checksum)."
            )

        try:
            from storage.services import StorageService

            StorageService.assert_quota_available(user, actual_size)
        except ImportError:
            pass

        rel_path, sha256, saved_size = storage_engine.save_stream(
            file_record.owner_id, uploaded_file, file_record.extension
        )

        next_version = file_record.current_version_number + 1
        FileVersion.objects.filter(file=file_record, is_current=True).update(is_current=False)

        version = FileVersion.objects.create(
            file=file_record,
            version_number=next_version,
            uploaded_by=user,
            file_size=saved_size,
            sha256_checksum=sha256,
            storage_path=rel_path,
            comment=comment or f"Version {next_version}",
            is_current=True,
        )

        file_record.file_size = saved_size
        file_record.sha256_checksum = sha256
        file_record.storage_path = rel_path
        file_record.current_version_number = next_version
        file_record.save(
            update_fields=[
                "file_size",
                "sha256_checksum",
                "storage_path",
                "current_version_number",
                "updated_at",
            ]
        )

        VersionService.enforce_retention_policy(file_record)

        try:
            from search.indexer import SearchIndexer

            SearchIndexer.index_file(file_record)
        except ImportError:
            pass

        AuditService.log_event(
            category=AuditLog.CATEGORY_FILE,
            action="file.version_uploaded",
            actor=user,
            resource_type="FileVersion",
            resource_id=str(version.id),
            resource_name=f"{file_record.name} v{next_version}",
            ip_address=ip_address,
            details={"sha256": sha256, "size": saved_size},
        )
        return version

    @staticmethod
    @transaction.atomic
    def restore_version(user, file_record: FileRecord, version_number: int, ip_address: str | None = None) -> FileVersion:
        FileService.assert_file_access(user, file_record, required=PERM_EDIT)
        target = FileVersion.objects.filter(file=file_record, version_number=version_number).first()
        if not target:
            raise ResourceNotFoundError(f"Version {version_number} not found.")

        copied_path = storage_engine.copy_object(
            target.storage_path, file_record.owner_id, file_record.extension
        )
        next_version = file_record.current_version_number + 1
        FileVersion.objects.filter(file=file_record, is_current=True).update(is_current=False)

        restored = FileVersion.objects.create(
            file=file_record,
            version_number=next_version,
            uploaded_by=user,
            file_size=target.file_size,
            sha256_checksum=target.sha256_checksum,
            storage_path=copied_path,
            comment=f"Restored from v{version_number}",
            is_current=True,
        )

        file_record.file_size = target.file_size
        file_record.sha256_checksum = target.sha256_checksum
        file_record.storage_path = copied_path
        file_record.current_version_number = next_version
        file_record.save(
            update_fields=[
                "file_size",
                "sha256_checksum",
                "storage_path",
                "current_version_number",
                "updated_at",
            ]
        )

        AuditService.log_event(
            category=AuditLog.CATEGORY_FILE,
            action="file.version_restored",
            actor=user,
            resource_type="FileVersion",
            resource_id=str(restored.id),
            resource_name=f"{file_record.name} v{next_version}",
            ip_address=ip_address,
            details={"restored_from": version_number},
        )
        return restored

    @staticmethod
    def compare_versions(user, file_record: FileRecord, v1_num: int, v2_num: int) -> dict:
        FileService.assert_file_access(user, file_record, required=PERM_READ)
        v1 = FileVersion.objects.filter(file=file_record, version_number=v1_num).first()
        v2 = FileVersion.objects.filter(file=file_record, version_number=v2_num).first()
        if not v1 or not v2:
            raise ResourceNotFoundError("One or both requested versions do not exist.")
        delta = v2.file_size - v1.file_size
        return {
            "file_id": str(file_record.id),
            "file_name": file_record.name,
            "version_a": {
                "version_number": v1.version_number,
                "size_bytes": v1.file_size,
                "size_display": v1.size_display,
                "sha256": v1.sha256_checksum,
                "created_at": v1.created_at.isoformat(),
            },
            "version_b": {
                "version_number": v2.version_number,
                "size_bytes": v2.file_size,
                "size_display": v2.size_display,
                "sha256": v2.sha256_checksum,
                "created_at": v2.created_at.isoformat(),
            },
            "identical_content": v1.sha256_checksum == v2.sha256_checksum,
            "size_delta_bytes": delta,
            "size_delta_display": ("+" if delta > 0 else "") + format_bytes(abs(delta)),
        }

    @staticmethod
    def prepare_version_download(user, file_record: FileRecord, version_number: int) -> tuple[Path, FileVersion]:
        FileService.assert_file_access(user, file_record, required=PERM_DOWNLOAD)
        version = FileVersion.objects.filter(file=file_record, version_number=version_number).first()
        if not version:
            raise ResourceNotFoundError("Version not found.")
        disk_path = storage_engine.resolve_path(version.storage_path)
        if not disk_path.exists():
            raise ResourceNotFoundError("Version payload missing from local storage.")
        return disk_path, version

    @staticmethod
    def enforce_retention_policy(file_record: FileRecord) -> int:
        policy = VersionRetentionPolicy.objects.filter(is_active=True).first()
        max_versions = (
            policy.max_versions_per_file
            if policy
            else settings.CLOUDVAULT_MAX_VERSIONS_PER_FILE
        )
        versions = list(
            FileVersion.objects.filter(file=file_record).order_by("-version_number")
        )
        if len(versions) <= max_versions:
            return 0
        to_prune = [v for v in versions[max_versions:] if not v.is_current]
        pruned = 0
        for v in to_prune:
            if v.storage_path != file_record.storage_path:
                storage_engine.delete_object(v.storage_path)
            v.delete()
            pruned += 1
        return pruned
