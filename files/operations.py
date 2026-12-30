"""File operations: rename, move, copy, bulk actions, tags, favorites, ownership transfer."""
from __future__ import annotations

from pathlib import Path

from django.db import transaction

from audit.models import AuditLog
from audit.services import AuditService
from core.constants import PERM_EDIT, PERM_MANAGE, PERM_READ
from core.exceptions import ResourceNotFoundError
from core.utils import categorize_extension, detect_mime_type
from core.validators import sanitize_filename, validate_file_extension
from files.models import Favorite, FileMetadata, FilePermission, FileRecord, FileTag
from files.services import FileService
from files.storage_engine import storage_engine
from folders.models import Folder
from folders.services import FolderService


class FileOperationsService:
    """Service for mutating, organizing, tagging, and transferring files."""

    @staticmethod
    def rename_file(user, file_record: FileRecord, new_name: str, ip_address: str | None = None) -> FileRecord:
        FileService.assert_file_access(user, file_record, required=PERM_EDIT)
        clean_name = sanitize_filename(new_name)
        validate_file_extension(clean_name)

        old_name = file_record.name
        file_record.name = clean_name
        file_record.extension = Path(clean_name).suffix.lower()
        file_record.mime_type = detect_mime_type(clean_name)
        file_record.category = categorize_extension(file_record.extension)
        file_record.save(update_fields=["name", "extension", "mime_type", "category", "updated_at"])

        AuditService.log_event(
            category=AuditLog.CATEGORY_FILE,
            action="file.renamed",
            actor=user,
            resource_type="FileRecord",
            resource_id=str(file_record.id),
            resource_name=file_record.name,
            ip_address=ip_address,
            details={"old_name": old_name, "new_name": clean_name},
        )
        return file_record

    @staticmethod
    def move_file(user, file_record: FileRecord, target_folder: Folder | None, ip_address: str | None = None) -> FileRecord:
        FileService.assert_file_access(user, file_record, required=PERM_EDIT)
        if target_folder is not None:
            FolderService.assert_folder_access(user, target_folder, required=PERM_EDIT)

        old_folder_id = str(file_record.folder_id) if file_record.folder_id else None
        file_record.folder = target_folder
        file_record.save(update_fields=["folder", "updated_at"])

        AuditService.log_event(
            category=AuditLog.CATEGORY_FILE,
            action="file.moved",
            actor=user,
            resource_type="FileRecord",
            resource_id=str(file_record.id),
            resource_name=file_record.name,
            ip_address=ip_address,
            details={"from_folder": old_folder_id, "to_folder": str(target_folder.id) if target_folder else None},
        )
        return file_record

    @staticmethod
    @transaction.atomic
    def copy_file(user, file_record: FileRecord, target_folder: Folder | None = None, new_name: str | None = None) -> FileRecord:
        FileService.assert_file_access(user, file_record, required=PERM_READ)
        if target_folder is not None:
            FolderService.assert_folder_access(user, target_folder, required=PERM_EDIT)

        try:
            from storage.services import StorageService

            StorageService.assert_quota_available(user, file_record.file_size)
        except ImportError:
            pass

        copy_name = sanitize_filename(new_name or f"Copy of {file_record.name}")
        new_storage_path = storage_engine.copy_object(
            file_record.storage_path, user.id, file_record.extension
        )
        copied = FileRecord.objects.create(
            owner=user,
            folder=target_folder,
            name=copy_name,
            extension=file_record.extension,
            mime_type=file_record.mime_type,
            category=file_record.category,
            file_size=file_record.file_size,
            sha256_checksum=file_record.sha256_checksum,
            storage_path=new_storage_path,
            description=file_record.description,
        )

        orig_meta = getattr(file_record, "extracted_metadata", None)
        if orig_meta:
            FileMetadata.objects.create(
                file=copied,
                width=orig_meta.width,
                height=orig_meta.height,
                page_count=orig_meta.page_count,
                word_count=orig_meta.word_count,
                sheet_count=orig_meta.sheet_count,
                row_count=orig_meta.row_count,
                encoding=orig_meta.encoding,
                author=orig_meta.author,
                title=orig_meta.title,
                extra=orig_meta.extra,
            )

        AuditService.log_event(
            category=AuditLog.CATEGORY_FILE,
            action="file.copied",
            actor=user,
            resource_type="FileRecord",
            resource_id=str(copied.id),
            resource_name=copied.name,
            details={"source_file_id": str(file_record.id)},
        )
        return copied

    @staticmethod
    def bulk_move(user, file_ids: list, target_folder: Folder | None) -> int:
        files = FileRecord.objects.filter(id__in=file_ids)
        count = 0
        for f in files:
            FileOperationsService.move_file(user, f, target_folder)
            count += 1
        return count

    @staticmethod
    def bulk_copy(user, file_ids: list, target_folder: Folder | None) -> list[FileRecord]:
        files = FileRecord.objects.filter(id__in=file_ids)
        return [FileOperationsService.copy_file(user, f, target_folder) for f in files]

    @staticmethod
    def add_tag(user, file_record: FileRecord, tag_name: str, color: str = "#6366f1") -> FileTag:
        FileService.assert_file_access(user, file_record, required=PERM_EDIT)
        tag, _ = FileTag.objects.get_or_create(
            file=file_record,
            name=tag_name.strip().lower()[:64],
            defaults={"color": color, "created_by": user},
        )
        return tag

    @staticmethod
    def remove_tag(user, file_record: FileRecord, tag_name: str) -> None:
        FileService.assert_file_access(user, file_record, required=PERM_EDIT)
        deleted, _ = FileTag.objects.filter(file=file_record, name=tag_name.strip().lower()).delete()
        if not deleted:
            raise ResourceNotFoundError("Tag not found on file.")

    @staticmethod
    def toggle_favorite(user, file_record: FileRecord) -> bool:
        FileService.assert_file_access(user, file_record, required=PERM_READ)
        fav = Favorite.objects.filter(user=user, file=file_record).first()
        if fav:
            fav.delete()
            return False
        Favorite.objects.create(user=user, file=file_record)
        return True

    @staticmethod
    @transaction.atomic
    def transfer_ownership(current_owner, file_record: FileRecord, new_owner, ip_address: str | None = None) -> FileRecord:
        FileService.assert_file_access(current_owner, file_record, required=PERM_MANAGE)
        old_owner_name = file_record.owner.username
        file_record.owner = new_owner
        file_record.folder = None
        file_record.save(update_fields=["owner", "folder", "updated_at"])

        FilePermission.objects.update_or_create(
            file=file_record,
            user=current_owner,
            defaults={"permission": PERM_READ, "granted_by": new_owner},
        )
        AuditService.log_event(
            category=AuditLog.CATEGORY_PERMISSION,
            action="file.ownership_transferred",
            actor=current_owner,
            resource_type="FileRecord",
            resource_id=str(file_record.id),
            resource_name=file_record.name,
            ip_address=ip_address,
            details={"from": old_owner_name, "to": new_owner.username},
        )
        return file_record
