"""Parametrized notification center and storage quota/analytics matrix tests."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from files.services import FileService
from notifications.models import Notification
from notifications.services import NotificationService
from storage.models import StorageQuota
from storage.services import StorageService


@pytest.mark.django_db
class TestNotificationsAndStorageMatrix:
    @pytest.mark.parametrize(
        "notif_type",
        [
            Notification.TYPE_UPLOAD,
            Notification.TYPE_SHARE,
            Notification.TYPE_UPDATE,
            Notification.TYPE_QUOTA,
            Notification.TYPE_EXPIRATION,
            Notification.TYPE_TEAM,
            Notification.TYPE_SYSTEM,
        ],
    )
    def test_all_notification_types_create_and_mark_read(self, editor_user, notif_type):
        n = NotificationService.create_notification(
            recipient=editor_user,
            notification_type=notif_type,
            title=f"Title {notif_type}",
            message=f"Body {notif_type}",
            action_url="/dashboard/",
        )
        assert n.is_read is False
        NotificationService.mark_as_read(editor_user, n.id)
        n.refresh_from_db()
        assert n.is_read is True

    @pytest.mark.parametrize(
        "quota_bytes,file_bytes,should_pass",
        [
            (1000, 500, True),
            (1000, 1000, True),
            (1000, 1001, False),
            (5000, 2500, True),
            (100, 200, False),
        ],
    )
    def test_storage_quota_boundary_matrix(self, editor_user, quota_bytes, file_bytes, should_pass):
        StorageQuota.objects.update_or_create(
            user=editor_user, defaults={"quota_bytes": quota_bytes, "is_unlimited": False}
        )
        if should_pass:
            rec = FileService.upload_file(
                owner=editor_user,
                uploaded_file=SimpleUploadedFile("q.txt", b"a" * file_bytes),
            )
            assert rec.file_size == file_bytes
        else:
            from core.exceptions import StorageQuotaExceededError

            with pytest.raises(StorageQuotaExceededError):
                FileService.upload_file(
                    owner=editor_user,
                    uploaded_file=SimpleUploadedFile("q.txt", b"a" * file_bytes),
                )

    @pytest.mark.parametrize("dup_count", [2, 3, 4])
    def test_duplicate_detection_reclaimable_bytes(self, editor_user, dup_count):
        payload = b"identical-payload-xyz"
        for idx in range(dup_count):
            FileService.upload_file(
                owner=editor_user,
                uploaded_file=SimpleUploadedFile(f"dup_{idx}.txt", payload),
            )
        dups = StorageService.detect_duplicates(editor_user)
        assert len(dups) == 1
        assert dups[0]["count"] == dup_count
        assert dups[0]["reclaimable_bytes"] == (dup_count - 1) * len(payload)
