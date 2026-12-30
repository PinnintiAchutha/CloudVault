"""Tests for FolderService, hierarchy traversal, cycle detection, size calc, and APIs."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from core.constants import PERM_EDIT, PERM_READ
from core.exceptions import ConflictError, PermissionDeniedError, ValidationError
from files.services import FileService
from folders.models import Folder, StarredFolder
from folders.services import FolderService


@pytest.mark.django_db
class TestFolderService:
    def test_create_nested_folders_and_full_path(self, editor_user):
        root = FolderService.create_folder(owner=editor_user, name="Projects")
        child = FolderService.create_folder(owner=editor_user, name="2026", parent=root)
        grand = FolderService.create_folder(owner=editor_user, name="Q1", parent=child)
        assert grand.full_path == "/Projects/2026/Q1"
        assert [a.id for a in grand.get_ancestors()] == [root.id, child.id]

    def test_duplicate_folder_name_same_parent_raises_conflict(self, editor_user):
        FolderService.create_folder(owner=editor_user, name="Finance")
        with pytest.raises(ConflictError):
            FolderService.create_folder(owner=editor_user, name="Finance")

    def test_move_folder_prevents_self_and_descendant_cycle(self, editor_user):
        a = FolderService.create_folder(owner=editor_user, name="A")
        b = FolderService.create_folder(owner=editor_user, name="B", parent=a)
        c = FolderService.create_folder(owner=editor_user, name="C", parent=b)

        with pytest.raises(ValidationError):
            FolderService.move_folder(editor_user, a, a)
        with pytest.raises(ValidationError):
            FolderService.move_folder(editor_user, a, c)

    def test_copy_folder_recursively(self, editor_user):
        src = FolderService.create_folder(owner=editor_user, name="Templates")
        FolderService.create_folder(owner=editor_user, name="HR", parent=src)
        copied = FolderService.copy_folder(editor_user, src, None, new_name="Templates Backup")
        assert copied.subfolders.filter(name="HR").exists()

    def test_calculate_folder_size_includes_nested_files(self, editor_user):
        parent = FolderService.create_folder(owner=editor_user, name="Root")
        sub = FolderService.create_folder(owner=editor_user, name="Sub", parent=parent)
        FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile("a.txt", b"12345"), folder=parent)
        FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile("b.txt", b"1234567890"), folder=sub)
        assert FolderService.calculate_folder_size(parent) == 15

    def test_folder_permissions_and_starring(self, editor_user, second_user):
        folder = FolderService.create_folder(owner=editor_user, name="SharedSec")
        with pytest.raises(PermissionDeniedError):
            FolderService.assert_folder_access(second_user, folder, required=PERM_READ)

        FolderService.grant_permission(editor_user, folder, second_user, PERM_EDIT)
        FolderService.assert_folder_access(second_user, folder, required=PERM_EDIT)

        assert FolderService.toggle_star(editor_user, folder) is True
        assert StarredFolder.objects.filter(user=editor_user, folder=folder).exists()
        assert FolderService.toggle_star(editor_user, folder) is False

    def test_folder_api_crud_and_tree(self, auth_api_client):
        r1 = auth_api_client.post("/folders/api/items/", {"name": "API Folder"}, format="json")
        assert r1.status_code == 201
        fid = r1.data["id"]

        r2 = auth_api_client.post(f"/folders/api/items/{fid}/rename/", {"name": "Renamed API"}, format="json")
        assert r2.status_code == 200
        assert r2.data["name"] == "Renamed API"

        tree = auth_api_client.get("/folders/api/items/tree/")
        assert tree.status_code == 200
        assert len(tree.data) >= 1
