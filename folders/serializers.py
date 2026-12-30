"""DRF serializers for folders and folder permissions."""
from __future__ import annotations

from rest_framework import serializers

from core.utils import format_bytes
from folders.models import Folder, FolderPermission
from folders.services import FolderService


class FolderSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source="owner.username", read_only=True)
    full_path = serializers.ReadOnlyField()
    total_size_bytes = serializers.SerializerMethodField()
    total_size_display = serializers.SerializerMethodField()

    class Meta:
        model = Folder
        fields = [
            "id",
            "name",
            "owner_username",
            "parent",
            "description",
            "color",
            "is_team_folder",
            "full_path",
            "total_size_bytes",
            "total_size_display",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "owner_username", "full_path", "created_at", "updated_at"]

    def get_total_size_bytes(self, obj: Folder) -> int:
        return FolderService.calculate_folder_size(obj)

    def get_total_size_display(self, obj: Folder) -> str:
        return format_bytes(self.get_total_size_bytes(obj))


class FolderPermissionSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = FolderPermission
        fields = ["id", "folder", "user", "username", "permission", "created_at"]
        read_only_fields = ["id", "username", "created_at"]
