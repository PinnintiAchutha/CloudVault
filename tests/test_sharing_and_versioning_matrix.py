"""Parametrized sharing and version control matrix tests."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from core.constants import PERM_DOWNLOAD, PERM_EDIT, PERM_MANAGE, PERM_READ
from core.exceptions import PermissionDeniedError, ShareExpiredError
from files.services import FileService
from sharing.services import SharingService
from versioning.services import VersionService


@pytest.mark.django_db
class TestSharingAndVersioningMatrix:
    @pytest.mark.parametrize(
        "perm,can_download",
        [
            (PERM_READ, False),
            (PERM_DOWNLOAD, True),
            (PERM_EDIT, True),
            (PERM_MANAGE, True),
        ],
    )
    def test_share_permission_download_matrix(self, editor_user, second_user, sample_text_file, perm, can_download):
        rec = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        share = SharingService.share_file(
            shared_by=editor_user,
            file_record=rec,
            shared_with=second_user,
            permission=perm,
        )
        if can_download:
            res = SharingService.validate_file_share_access(
                share.share_token, user=second_user, require_download=True
            )
            assert res.download_count == 1
        else:
            with pytest.raises(PermissionDeniedError):
                SharingService.validate_file_share_access(
                    share.share_token, user=second_user, require_download=True
                )

    @pytest.mark.parametrize("max_dl", [1, 2, 3])
    def test_share_max_downloads_enforced(self, editor_user, sample_text_file, max_dl):
        rec = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        share = SharingService.share_file(
            shared_by=editor_user,
            file_record=rec,
            is_link_share=True,
            requires_authentication=False,
            permission=PERM_DOWNLOAD,
            max_downloads=max_dl,
        )
        for _ in range(max_dl):
            SharingService.validate_file_share_access(share.share_token, require_download=True)
        with pytest.raises(ShareExpiredError):
            SharingService.validate_file_share_access(share.share_token, require_download=True)

    @pytest.mark.parametrize("num_versions", [2, 3, 5])
    def test_multi_version_history_and_compare_matrix(self, editor_user, num_versions):
        rec = FileService.upload_file(
            owner=editor_user, uploaded_file=SimpleUploadedFile("multi.txt", b"v1")
        )
        for idx in range(2, num_versions + 1):
            VersionService.upload_new_version(
                user=editor_user,
                file_record=rec,
                uploaded_file=SimpleUploadedFile("multi.txt", f"version-{idx}".encode()),
            )
        rec.refresh_from_db()
        assert rec.current_version_number == num_versions
        cmp_data = VersionService.compare_versions(editor_user, rec, 1, num_versions)
        assert cmp_data["identical_content"] is False
