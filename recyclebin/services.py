"""Recycle bin services: soft delete, restore, bulk restore, permanent purge."""
from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from audit.models import AuditLog
from audit.services import AuditService
from core.constants import PERM_MANAGE
from core.exceptions import PermissionDeniedError, ResourceNotFoundError, ValidationError
from files.models import FileRecord
from files.services import FileService
from files.storage_engine import storage_engine
from folders.models import Folder
from folders.services import FolderService
from recyclebin.models import TrashItem, TrashRetentionPolicy


class RecycleBinService:
    """Service layer for soft deletion, restoration, and retention-enforced permanent purge."""

    @staticmethod
    def get_retention_days() -> int:
        policy = TrashRetentionPolicy.objects.filter(is_active=True).first()
        return policy.retention_days if policy else settings.CLOUDVAULT_TRASH_RETENTION_DAYS

    @staticmethod
    @transaction.atomic
    def soft_delete_file(user, file_record: FileRecord, ip_address: str | None = None) -> TrashItem:
        FileService.assert_file_access(user, file_record, required=PERM_MANAGE)
        file_record.soft_delete()
        purge_at = timezone.now() + timedelta(days=RecycleBinService.get_retention_days())
        trash_item = TrashItem.objects.create(
            owner=file_record.owner,
            deleted_by=user,
            item_type=TrashItem.ITEM_FILE,
            item_id=file_record.id,
            item_name=file_record.name,
            original_folder_id=file_record.folder_id,
            size_bytes=file_record.file_size,
            scheduled_purge_at=purge_at,
        )
        AuditService.log_event(
            category=AuditLog.CATEGORY_FILE,
            action="file.soft_deleted",
            actor=user,
            resource_type="FileRecord",
            resource_id=str(file_record.id),
            resource_name=file_record.name,
            ip_address=ip_address,
        )
        return trash_item

    @staticmethod
    def bulk_soft_delete_files(user, file_ids: list, ip_address: str | None = None) -> int:
        files = FileRecord.objects.filter(id__in=file_ids)
        count = 0
        for f in files:
            RecycleBinService.soft_delete_file(user, f, ip_address=ip_address)
            count += 1
        return count

    @staticmethod
    @transaction.atomic
    def soft_delete_folder(user, folder: Folder, ip_address: str | None = None) -> TrashItem:
        FolderService.assert_folder_access(user, folder, required=PERM_MANAGE)
        descendant_ids = folder.get_descendant_ids()
        all_folder_ids = [folder.id] + descendant_ids

        for f in FileRecord.objects.filter(folder_id__in=all_folder_ids):
            f.soft_delete()
        for sub in Folder.objects.filter(id__in=descendant_ids):
            sub.soft_delete()
        folder.soft_delete()

        purge_at = timezone.now() + timedelta(days=RecycleBinService.get_retention_days())
        trash_item = TrashItem.objects.create(
            owner=folder.owner,
            deleted_by=user,
            item_type=TrashItem.ITEM_FOLDER,
            item_id=folder.id,
            item_name=folder.name,
            original_folder_id=folder.parent_id,
            size_bytes=0,
            scheduled_purge_at=purge_at,
        )
        AuditService.log_event(
            category=AuditLog.CATEGORY_FOLDER,
            action="folder.soft_deleted",
            actor=user,
            resource_type="Folder",
            resource_id=str(folder.id),
            resource_name=folder.name,
            ip_address=ip_address,
        )
        return trash_item

    @staticmethod
    @transaction.atomic
    def restore_item(user, trash_item: TrashItem, ip_address: str | None = None) -> TrashItem:
        if trash_item.owner_id != user.id and not user.is_superuser:
            raise PermissionDeniedError("You do not have permission to restore this item.")
        if not trash_item.is_in_trash:
            raise ValidationError("Item is not currently in the recycle bin.")

        if trash_item.item_type == TrashItem.ITEM_FILE:
            file_obj = FileRecord.all_objects.filter(id=trash_item.item_id).first()
            if file_obj:
                file_obj.restore()
        elif trash_item.item_type == TrashItem.ITEM_FOLDER:
            folder_obj = Folder.all_objects.filter(id=trash_item.item_id).first()
            if folder_obj:
                folder_obj.restore()
                FileRecord.all_objects.filter(folder=folder_obj, is_deleted=True).update(
                    is_deleted=False, deleted_at=None
                )

        trash_item.restored_at = timezone.now()
        trash_item.save(update_fields=["restored_at", "updated_at"])

        AuditService.log_event(
            category=AuditLog.CATEGORY_FILE,
            action="recyclebin.restored",
            actor=user,
            resource_type=trash_item.item_type,
            resource_id=str(trash_item.item_id),
            resource_name=trash_item.item_name,
            ip_address=ip_address,
        )
        return trash_item

    @staticmethod
    def bulk_restore(user, trash_item_ids: list, ip_address: str | None = None) -> int:
        items = TrashItem.objects.filter(id__in=trash_item_ids, restored_at__isnull=True, permanently_deleted_at__isnull=True)
        count = 0
        for item in items:
            RecycleBinService.restore_item(user, item, ip_address=ip_address)
            count += 1
        return count

    @staticmethod
    @transaction.atomic
    def permanent_delete(user, trash_item: TrashItem, *, confirmed: bool = False, ip_address: str | None = None) -> None:
        if trash_item.owner_id != user.id and not user.is_superuser:
            raise PermissionDeniedError("You do not have permission to permanently delete this item.")
        policy = TrashRetentionPolicy.objects.filter(is_active=True).first()
        if (policy is None or policy.require_confirmation_for_permanent_delete) and not confirmed:
            raise ValidationError("Explicit confirmation is required before permanent deletion.")

        if trash_item.item_type == TrashItem.ITEM_FILE:
            file_obj = FileRecord.all_objects.filter(id=trash_item.item_id).first()
            if file_obj:
                for ver in file_obj.versions.all():
                    storage_engine.delete_object(ver.storage_path)
                storage_engine.delete_object(file_obj.storage_path)
                file_obj.delete()
        elif trash_item.item_type == TrashItem.ITEM_FOLDER:
            folder_obj = Folder.all_objects.filter(id=trash_item.item_id).first()
            if folder_obj:
                for f in FileRecord.all_objects.filter(folder=folder_obj):
                    storage_engine.delete_object(f.storage_path)
                    f.delete()
                folder_obj.delete()

        trash_item.permanently_deleted_at = timezone.now()
        trash_item.save(update_fields=["permanently_deleted_at", "updated_at"])

        AuditService.log_event(
            category=AuditLog.CATEGORY_FILE,
            action="recyclebin.permanently_deleted",
            actor=user,
            resource_type=trash_item.item_type,
            resource_id=str(trash_item.item_id),
            resource_name=trash_item.item_name,
            ip_address=ip_address,
        )

    @staticmethod
    def cleanup_expired() -> int:
        """Purge all trash items past their scheduled_purge_at timestamp."""
        policy = TrashRetentionPolicy.objects.filter(is_active=True).first()
        if policy and not policy.auto_purge_enabled:
            return 0
        expired = TrashItem.objects.filter(
            restored_at__isnull=True,
            permanently_deleted_at__isnull=True,
            scheduled_purge_at__lte=timezone.now(),
        )
        count = 0
        for item in expired:
            RecycleBinService.permanent_delete(item.owner, item, confirmed=True)
            count += 1
        return count
