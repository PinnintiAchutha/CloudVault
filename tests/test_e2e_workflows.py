"""End-to-end enterprise workflow tests for CloudVault."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command

from backups.models import BackupRecord
from backups.services import BackupService
from collaboration.services import CollaborationService
from files.models import FileRecord
from files.services import FileService
from folders.services import FolderService
from notifications.models import Notification
from previews.services import PreviewService
from recyclebin.services import RecycleBinService
from search.services import SearchService
from sharing.services import SharingService
from versioning.services import VersionService


@pytest.mark.django_db
class TestEndToEndWorkflows:
    def test_full_document_lifecycle_e2e(self, editor_user, second_user, admin_user):
        # 1. Create folder hierarchy
        root = FolderService.create_folder(owner=editor_user, name="Legal")
        sub = FolderService.create_folder(owner=editor_user, name="Contracts", parent=root)

        # 2. Upload document
        f = FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("nda.txt", b"Non-disclosure agreement v1"),
            folder=sub,
        )
        assert Notification.objects.filter(recipient=editor_user).exists()

        # 3. Upload new version
        v2 = VersionService.upload_new_version(
            user=editor_user,
            file_record=f,
            uploaded_file=SimpleUploadedFile("nda.txt", b"Non-disclosure agreement v2 signed"),
            comment="Signed copy",
        )
        assert v2.version_number == 2

        # 4. Preview & Comment
        preview = PreviewService.get_file_preview(editor_user, f)
        assert preview["preview"]["supported"] is True
        CollaborationService.add_comment(editor_user, f, "Reviewed and approved.")

        # 5. Share with second user
        share = SharingService.share_file(
            shared_by=editor_user,
            file_record=f,
            shared_with=second_user,
            permission="download",
        )
        assert SharingService.validate_file_share_access(share.share_token, user=second_user).id == share.id

        # 6. Search
        found = SearchService.search_files(editor_user, query="signed")
        assert f.id in [x.id for x in found]

        # 7. Soft delete & restore
        trash = RecycleBinService.soft_delete_file(editor_user, f)
        assert FileRecord.objects.filter(id=f.id).count() == 0
        RecycleBinService.restore_item(editor_user, trash)
        assert FileRecord.objects.filter(id=f.id).exists()

        # 8. Backup & verify
        backup = BackupService.create_backup(
            created_by=admin_user, name="e2e_backup", backup_type=BackupRecord.TYPE_FILES
        )
        verified = BackupService.verify_backup(backup, actor=admin_user)
        assert verified.status == BackupRecord.STATUS_VERIFIED

    def test_management_commands_execute_cleanly(self):
        call_command("seed_demo_data")
        call_command("verify_storage_integrity")
        call_command("rebuild_search_index")
        call_command("cleanup_recyclebin")
        call_command("run_scheduled_backup")
