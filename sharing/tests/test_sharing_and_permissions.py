"""Tests for SharingService, internal shares, link expiration, revocation, and permissions."""
from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from core.constants import PERM_DOWNLOAD, PERM_READ
from core.exceptions import PermissionDeniedError, ShareExpiredError
from files.services import FileService
from folders.services import FolderService
from sharing.services import SharingService


@pytest.mark.django_db
class TestSharingService:
    def test_internal_user_file_share_and_revoke(self, editor_user, second_user, sample_text_file):
        record = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        share = SharingService.share_file(
            shared_by=editor_user,
            file_record=record,
            shared_with=second_user,
            permission=PERM_DOWNLOAD,
        )
        assert share.is_valid
        validated = SharingService.validate_file_share_access(
            share.share_token, user=second_user, require_download=True
        )
        assert validated.download_count == 1

        SharingService.revoke_file_share(editor_user, share)
        with pytest.raises(ShareExpiredError):
            SharingService.validate_file_share_access(share.share_token, user=second_user)

    def test_read_only_share_blocks_download(self, editor_user, second_user, sample_text_file):
        record = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        share = SharingService.share_file(
            shared_by=editor_user,
            file_record=record,
            shared_with=second_user,
            permission=PERM_READ,
        )
        with pytest.raises(PermissionDeniedError):
            SharingService.validate_file_share_access(
                share.share_token, user=second_user, require_download=True
            )

    def test_expired_share_link_rejected(self, editor_user, sample_text_file):
        record = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        share = SharingService.share_file(
            shared_by=editor_user,
            file_record=record,
            is_link_share=True,
            requires_authentication=False,
            expires_in_hours=1,
        )
        share.expires_at = timezone.now() - timedelta(minutes=1)
        share.save(update_fields=["expires_at"])
        with pytest.raises(ShareExpiredError):
            SharingService.validate_file_share_access(share.share_token)

    def test_password_protected_share_link(self, editor_user, sample_text_file):
        record = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        share = SharingService.share_file(
            shared_by=editor_user,
            file_record=record,
            is_link_share=True,
            requires_authentication=False,
            link_password="SecretSharePassword!",
        )
        with pytest.raises(PermissionDeniedError):
            SharingService.validate_file_share_access(share.share_token, link_password="wrong")
        ok = SharingService.validate_file_share_access(
            share.share_token, link_password="SecretSharePassword!"
        )
        assert ok.id == share.id

    def test_folder_share_and_revoke(self, editor_user, second_user):
        folder = FolderService.create_folder(owner=editor_user, name="TeamDocs")
        f_share = SharingService.share_folder(
            shared_by=editor_user, folder=folder, shared_with=second_user, permission=PERM_READ
        )
        assert f_share.is_valid
        FolderService.assert_folder_access(second_user, folder, required=PERM_READ)
        SharingService.revoke_folder_share(editor_user, f_share)
        with pytest.raises(PermissionDeniedError):
            FolderService.assert_folder_access(second_user, folder, required=PERM_READ)
