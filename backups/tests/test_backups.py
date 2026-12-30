"""Tests for BackupService: create, verify SHA-256, and safe non-destructive restore."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from backups.models import BackupRecord
from backups.services import BackupService
from core.exceptions import IntegrityError
from files.services import FileService
from files.storage_engine import storage_engine


@pytest.mark.django_db
class TestBackupService:
    def test_create_verify_and_safe_restore_backup(self, admin_user, editor_user):
        rec = FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("important.txt", b"critical enterprise data"),
        )
        backup = BackupService.create_backup(
            created_by=admin_user, name="test_files_backup", backup_type=BackupRecord.TYPE_FILES
        )
        assert backup.status == BackupRecord.STATUS_COMPLETED
        assert backup.file_count >= 1

        verified = BackupService.verify_backup(backup, actor=admin_user)
        assert verified.status == BackupRecord.STATUS_VERIFIED

        # Delete live file on disk, then restore safely
        storage_engine.delete_object(rec.storage_path)
        assert not storage_engine.resolve_path(rec.storage_path).exists()

        restore_rec = BackupService.restore_backup_safely(
            backup, restored_by=admin_user, overwrite_missing_only=True
        )
        assert restore_rec.files_restored >= 1
        assert storage_engine.resolve_path(rec.storage_path).exists()

    def test_corrupted_backup_checksum_raises_integrity_error(self, admin_user):
        backup = BackupService.create_backup(
            created_by=admin_user, name="tamper_test", backup_type=BackupRecord.TYPE_FILES
        )
        backup.sha256_checksum = "0" * 64
        backup.save(update_fields=["sha256_checksum"])
        with pytest.raises(IntegrityError):
            BackupService.verify_backup(backup, actor=admin_user)
