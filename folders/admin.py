"""Admin registration for folder models."""
from django.contrib import admin

from folders.models import Folder, FolderPermission, StarredFolder


@admin.register(Folder)
class FolderAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "parent", "is_team_folder", "is_deleted", "created_at")
    list_filter = ("is_team_folder", "is_deleted")
    search_fields = ("name", "owner__username")


@admin.register(FolderPermission)
class FolderPermissionAdmin(admin.ModelAdmin):
    list_display = ("folder", "user", "permission", "granted_by")
    list_filter = ("permission",)


@admin.register(StarredFolder)
class StarredFolderAdmin(admin.ModelAdmin):
    list_display = ("user", "folder", "created_at")
