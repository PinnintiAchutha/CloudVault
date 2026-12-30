"""Folder management services: CRUD, hierarchy, copy/move, size calculation, permissions."""
from __future__ import annotations

from django.db import transaction
from django.db.models import Sum

from audit.models import AuditLog
from audit.services import AuditService
from core.constants import PERM_EDIT, PERM_MANAGE, PERM_READ
from core.exceptions import (
    ConflictError,
    PermissionDeniedError,
    ResourceNotFoundError,
    ValidationError,
)
from core.validators import validate_folder_name
from folders.models import Folder, FolderPermission, StarredFolder


class FolderService:
    """Service layer for folder organization, hierarchy, and access control."""

    @staticmethod
    def assert_folder_access(user, folder: Folder, required: str = PERM_READ) -> None:
        if user.is_superuser or getattr(user, "role", None) == "admin":
            return
        if folder.owner_id == user.id:
            return
        perm = FolderPermission.objects.filter(folder=folder, user=user).first()
        rank = {PERM_READ: 1, "download": 2, PERM_EDIT: 3, PERM_MANAGE: 4}
        if perm and rank.get(perm.permission, 0) >= rank.get(required, 1):
            return
        raise PermissionDeniedError("You do not have permission to access this folder.")

    @staticmethod
    @transaction.atomic
    def create_folder(
        *,
        owner,
        name: str,
        parent: Folder | None = None,
        description: str = "",
        color: str = "#3b82f6",
        is_team_folder: bool = False,
        ip_address: str | None = None,
    ) -> Folder:
        clean_name = validate_folder_name(name)
        if parent is not None:
            FolderService.assert_folder_access(owner, parent, required=PERM_EDIT)
            if parent.is_deleted:
                raise ValidationError("Cannot create a subfolder inside a deleted folder.")

        if Folder.objects.filter(owner=owner, parent=parent, name=clean_name).exists():
            raise ConflictError(f"A folder named '{clean_name}' already exists here.")

        folder = Folder.objects.create(
            name=clean_name,
            owner=owner,
            parent=parent,
            description=description,
            color=color,
            is_team_folder=is_team_folder,
        )
        AuditService.log_event(
            category=AuditLog.CATEGORY_FOLDER,
            action="folder.created",
            actor=owner,
            resource_type="Folder",
            resource_id=str(folder.id),
            resource_name=folder.name,
            ip_address=ip_address,
        )
        return folder

    @staticmethod
    def rename_folder(user, folder: Folder, new_name: str, ip_address: str | None = None) -> Folder:
        FolderService.assert_folder_access(user, folder, required=PERM_EDIT)
        clean_name = validate_folder_name(new_name)
        if (
            Folder.objects.filter(owner=folder.owner, parent=folder.parent, name=clean_name)
            .exclude(id=folder.id)
            .exists()
        ):
            raise ConflictError(f"A folder named '{clean_name}' already exists here.")

        old_name = folder.name
        folder.name = clean_name
        folder.save(update_fields=["name", "updated_at"])
        AuditService.log_event(
            category=AuditLog.CATEGORY_FOLDER,
            action="folder.renamed",
            actor=user,
            resource_type="Folder",
            resource_id=str(folder.id),
            resource_name=folder.name,
            ip_address=ip_address,
            details={"old_name": old_name, "new_name": clean_name},
        )
        return folder

    @staticmethod
    @transaction.atomic
    def move_folder(user, folder: Folder, new_parent: Folder | None, ip_address: str | None = None) -> Folder:
        FolderService.assert_folder_access(user, folder, required=PERM_EDIT)
        if new_parent is not None:
            FolderService.assert_folder_access(user, new_parent, required=PERM_EDIT)
            if new_parent.id == folder.id:
                raise ValidationError("Cannot move a folder into itself.")
            if new_parent.id in folder.get_descendant_ids():
                raise ValidationError("Cannot move a folder into one of its own subfolders.")

        if (
            Folder.objects.filter(owner=folder.owner, parent=new_parent, name=folder.name)
            .exclude(id=folder.id)
            .exists()
        ):
            raise ConflictError(f"Destination already contains a folder named '{folder.name}'.")

        folder.parent = new_parent
        folder.save(update_fields=["parent", "updated_at"])
        AuditService.log_event(
            category=AuditLog.CATEGORY_FOLDER,
            action="folder.moved",
            actor=user,
            resource_type="Folder",
            resource_id=str(folder.id),
            resource_name=folder.name,
            ip_address=ip_address,
            details={"new_parent_id": str(new_parent.id) if new_parent else None},
        )
        return folder

    @staticmethod
    @transaction.atomic
    def copy_folder(user, source: Folder, target_parent: Folder | None, new_name: str | None = None) -> Folder:
        FolderService.assert_folder_access(user, source, required=PERM_READ)
        if target_parent is not None:
            FolderService.assert_folder_access(user, target_parent, required=PERM_EDIT)

        base_name = validate_folder_name(new_name or source.name)
        candidate = base_name
        idx = 1
        while Folder.objects.filter(owner=user, parent=target_parent, name=candidate).exists():
            candidate = f"{base_name} ({idx})"
            idx += 1

        copied = Folder.objects.create(
            name=candidate,
            owner=user,
            parent=target_parent,
            description=source.description,
            color=source.color,
        )
        for sub in source.subfolders.filter(is_deleted=False):
            FolderService.copy_folder(user, sub, copied, sub.name)
        return copied

    @staticmethod
    def calculate_folder_size(folder: Folder) -> int:
        """Compute total size in bytes across all active files in folder and its descendants."""
        from files.models import FileRecord

        folder_ids = [folder.id] + folder.get_descendant_ids()
        agg = FileRecord.objects.filter(folder_id__in=folder_ids).aggregate(total=Sum("file_size"))
        return int(agg["total"] or 0)

    @staticmethod
    def get_folder_tree(user) -> list[dict]:
        """Build a nested tree representation of all active folders owned by user."""
        folders = list(Folder.objects.filter(owner=user).order_by("name"))
        nodes = {
            f.id: {
                "id": str(f.id),
                "name": f.name,
                "parent_id": str(f.parent_id) if f.parent_id else None,
                "color": f.color,
                "children": [],
            }
            for f in folders
        }
        roots = []
        for f in folders:
            node = nodes[f.id]
            if f.parent_id and f.parent_id in nodes:
                nodes[f.parent_id]["children"].append(node)
            else:
                roots.append(node)
        return roots

    @staticmethod
    def toggle_star(user, folder: Folder) -> bool:
        FolderService.assert_folder_access(user, folder, required=PERM_READ)
        existing = StarredFolder.objects.filter(user=user, folder=folder).first()
        if existing:
            existing.delete()
            return False
        StarredFolder.objects.create(user=user, folder=folder)
        return True

    @staticmethod
    def grant_permission(granter, folder: Folder, target_user, permission: str) -> FolderPermission:
        FolderService.assert_folder_access(granter, folder, required=PERM_MANAGE)
        perm, _ = FolderPermission.objects.update_or_create(
            folder=folder,
            user=target_user,
            defaults={"permission": permission, "granted_by": granter},
        )
        return perm

    @staticmethod
    def revoke_permission(revoker, folder: Folder, target_user) -> None:
        FolderService.assert_folder_access(revoker, folder, required=PERM_MANAGE)
        deleted, _ = FolderPermission.objects.filter(folder=folder, user=target_user).delete()
        if not deleted:
            raise ResourceNotFoundError("Folder permission not found.")
