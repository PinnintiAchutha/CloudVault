"""Tests for StorageService, quotas, duplicate detection, and optimization reports."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from core.exceptions import StorageQuotaExceededError
from files.services import FileService
from storage.models import StorageAlert, StorageQuota
from storage.services import StorageService


@pytest.mark.django_db
class TestStorageService:
    def test_quota_exceeded_blocks_upload(self, editor_user):
        StorageQuota.objects.create(user=editor_user, quota_bytes=50, warning_threshold_percent=80.0)
        with pytest.raises(StorageQuotaExceededError):
            FileService.upload_file(
                owner=editor_user,
                uploaded_file=SimpleUploadedFile("large.txt", b"x" * 100),
            )

    def test_quota_warning_alert_emitted_above_threshold(self, editor_user):
        StorageQuota.objects.create(user=editor_user, quota_bytes=100, warning_threshold_percent=50.0)
        FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("half.txt", b"x" * 60),
        )
        assert StorageAlert.objects.filter(user=editor_user).exists()

    def test_duplicate_detection_and_optimization_report(self, editor_user):
        payload = b"duplicate-binary-content-123"
        FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile("dup1.txt", payload))
        FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile("dup2.txt", payload))

        dups = StorageService.detect_duplicates(editor_user)
        assert len(dups) == 1
        assert dups[0]["count"] == 2
        assert dups[0]["reclaimable_bytes"] == len(payload)

        report = StorageService.optimization_report(editor_user)
        assert report["duplicate_groups"] == 1
        assert report["reclaimable_duplicate_bytes"] == len(payload)

    def test_storage_api_endpoints(self, auth_api_client, editor_user):
        FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile("a.txt", b"hello"))
        assert auth_api_client.get("/storage/api/summary/").status_code == 200
        assert auth_api_client.get("/storage/api/by-category/").status_code == 200
        assert auth_api_client.get("/storage/api/duplicates/").status_code == 200
        assert auth_api_client.get("/storage/api/large-files/?threshold=1").status_code == 200
        assert auth_api_client.get("/storage/api/optimization/").status_code == 200
