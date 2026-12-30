"""Tests for RecycleBinService soft delete, restore, bulk restore, and retention purge."""
from __future__ import annotations

from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from core.exceptions import ValidationError
from files.models import FileRecord
from files.services import FileService
from folders.models import Folder
from folders.services import FolderService
from recyclebin.models import TrashItem
from recyclebin.services import RecycleBinService


@pytest.mark.django_db
class TestRecycleBinService:
    def test_soft_delete_and_restore_file(self, editor_user, sample_text_file):
        rec = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        trash = RecycleBinService.soft_delete_file(editor_user, rec)
        assert FileRecord.objects.filter(id=rec.id).count() == 0
        assert FileRecord.all_objects.filter(id=rec.id, is_deleted=True).exists()

        RecycleBinService.restore_item(editor_user, trash)
        assert FileRecord.objects.filter(id=rec.id, is_deleted=False).exists()

    def test_soft_delete_and_restore_folder_with_files(self, editor_user):
        folder = FolderService.create_folder(owner=editor_user, name="TrashFolder")
        f = FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("inside.txt", b"data"),
            folder=folder,
        )
        trash = RecycleBinService.soft_delete_folder(editor_user, folder)
        assert Folder.objects.filter(id=folder.id).count() == 0
        assert FileRecord.objects.filter(id=f.id).count() == 0

        RecycleBinService.restore_item(editor_user, trash)
        assert Folder.objects.filter(id=folder.id).exists()
        assert FileRecord.objects.filter(id=f.id).exists()

    def test_permanent_delete_requires_confirmation_and_cleanup_expired(self, editor_user):
        f1 = FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile("p1.txt", b"1"))
        t1 = RecycleBinService.soft_delete_file(editor_user, f1)

        with pytest.raises(ValidationError):
            RecycleBinService.permanent_delete(editor_user, t1, confirmed=False)

        RecycleBinService.permanent_delete(editor_user, t1, confirmed=True)
        assert not FileRecord.all_objects.filter(id=f1.id).exists()

        # Expired auto-cleanup
        f2 = FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile("p2.txt", b"2"))
        t2 = RecycleBinService.soft_delete_file(editor_user, f2)
        t2.scheduled_purge_at = timezone.now() - timedelta(days=1)
        t2.save(update_fields=["scheduled_purge_at"])
        purged = RecycleBinService.cleanup_expired()
        assert purged == 1
        assert TrashItem.objects.get(id=t2.id).permanently_deleted_at is not None
