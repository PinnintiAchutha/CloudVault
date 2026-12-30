"""Folder models: Folder, FolderPermission, and StarredFolder."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from core.constants import PERM_READ, PERMISSION_CHOICES
from core.models import SoftDeleteModel, TimeStampedModel


class Folder(SoftDeleteModel):
    """Hierarchical folder with owner, parent nesting, and color/description metadata."""

    name = models.CharField(max_length=150, db_index=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="folders",
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="subfolders",
    )
    description = models.TextField(blank=True, max_length=500)
    color = models.CharField(max_length=16, default="#3b82f6")
    is_team_folder = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "cv_folders"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "parent", "name"],
                condition=models.Q(is_deleted=False),
                name="unique_active_folder_name_per_parent",
            ),
        ]
        indexes = [
            models.Index(fields=["owner", "parent", "is_deleted"]),
        ]

    def __str__(self) -> str:
        return self.name

    def get_ancestors(self) -> list["Folder"]:
        """Return ordered list of ancestor folders from root down to immediate parent."""
        ancestors: list[Folder] = []
        current = self.parent
        visited: set = {self.id}
        while current is not None and current.id not in visited:
            visited.add(current.id)
            ancestors.append(current)
            current = current.parent
        ancestors.reverse()
        return ancestors

    @property
    def full_path(self) -> str:
        parts = [a.name for a in self.get_ancestors()] + [self.name]
        return "/" + "/".join(parts)

    def get_descendant_ids(self) -> list:
        """Return IDs of all nested descendant folders (BFS)."""
        descendants = []
        queue = [self.id]
        visited = {self.id}
        while queue:
            current_id = queue.pop(0)
            child_ids = list(
                Folder.objects.filter(parent_id=current_id).values_list("id", flat=True)
            )
            for cid in child_ids:
                if cid not in visited:
                    visited.add(cid)
                    descendants.append(cid)
                    queue.append(cid)
        return descendants


class FolderPermission(TimeStampedModel):
    """Per-user access control entry on a Folder."""

    folder = models.ForeignKey(Folder, on_delete=models.CASCADE, related_name="permissions")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="folder_permissions",
    )
    permission = models.CharField(max_length=20, choices=PERMISSION_CHOICES, default=PERM_READ)
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="granted_folder_permissions",
    )

    class Meta:
        db_table = "cv_folder_permissions"
        unique_together = ("folder", "user")

    def __str__(self) -> str:
        return f"{self.folder.name} -> {self.user.username} ({self.permission})"


class StarredFolder(TimeStampedModel):
    """User-starred folders for quick access."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="starred_folders",
    )
    folder = models.ForeignKey(
        Folder,
        on_delete=models.CASCADE,
        related_name="starred_by",
    )

    class Meta:
        db_table = "cv_starred_folders"
        unique_together = ("user", "folder")

    def __str__(self) -> str:
        return f"Starred({self.user.username}, {self.folder.name})"
