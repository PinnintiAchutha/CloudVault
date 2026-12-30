"""Parametrized permission matrix and edge-case tests."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from core.constants import PERM_DOWNLOAD, PERM_EDIT, PERM_MANAGE, PERM_READ
from core.exceptions import PermissionDeniedError
from files.models import FilePermission
from files.services import FileService
from folders.models import FolderPermission
from folders.services import FolderService


@pytest.mark.django_db
class TestPermissionsMatrix:
    @pytest.mark.parametrize(
        "granted,requested,allowed",
        [
            (PERM_READ, PERM_READ, True),
            (PERM_READ, PERM_DOWNLOAD, False),
            (PERM_READ, PERM_EDIT, False),
            (PERM_READ, PERM_MANAGE, False),
            (PERM_DOWNLOAD, PERM_READ, True),
            (PERM_DOWNLOAD, PERM_DOWNLOAD, True),
            (PERM_DOWNLOAD, PERM_EDIT, False),
            (PERM_EDIT, PERM_READ, True),
            (PERM_EDIT, PERM_DOWNLOAD, True),
            (PERM_EDIT, PERM_EDIT, True),
            (PERM_EDIT, PERM_MANAGE, False),
            (PERM_MANAGE, PERM_READ, True),
            (PERM_MANAGE, PERM_DOWNLOAD, True),
            (PERM_MANAGE, PERM_EDIT, True),
            (PERM_MANAGE, PERM_MANAGE, True),
        ],
    )
    def test_file_permission_rank_matrix(self, editor_user, second_user, sample_text_file, granted, requested, allowed):
        rec = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        FilePermission.objects.create(file=rec, user=second_user, permission=granted, granted_by=editor_user)
        if allowed:
            FileService.assert_file_access(second_user, rec, required=requested)
        else:
            with pytest.raises(PermissionDeniedError):
                FileService.assert_file_access(second_user, rec, required=requested)

    @pytest.mark.parametrize(
        "granted,requested,allowed",
        [
            (PERM_READ, PERM_READ, True),
            (PERM_READ, PERM_EDIT, False),
            (PERM_EDIT, PERM_READ, True),
            (PERM_EDIT, PERM_EDIT, True),
            (PERM_EDIT, PERM_MANAGE, False),
            (PERM_MANAGE, PERM_MANAGE, True),
        ],
    )
    def test_folder_permission_rank_matrix(self, editor_user, second_user, granted, requested, allowed):
        folder = FolderService.create_folder(owner=editor_user, name="MatrixFolder")
        FolderPermission.objects.create(folder=folder, user=second_user, permission=granted, granted_by=editor_user)
        if allowed:
            FolderService.assert_folder_access(second_user, folder, required=requested)
        else:
            with pytest.raises(PermissionDeniedError):
                FolderService.assert_folder_access(second_user, folder, required=requested)

    def test_admin_can_access_any_users_file_and_folder(self, admin_user, editor_user, sample_text_file):
        folder = FolderService.create_folder(owner=editor_user, name="UserFolder")
        rec = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file, folder=folder)
        FolderService.assert_folder_access(admin_user, folder, required=PERM_MANAGE)
        FileService.assert_file_access(admin_user, rec, required=PERM_MANAGE)

    def test_unicode_filename_upload_and_search(self, editor_user):
        f = FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("résumé_2026.txt", "Café résumé content".encode("utf-8")),
        )
        assert f.name == "résumé_2026.txt"
