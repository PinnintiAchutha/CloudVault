"""Tests for VersionService, content hash deduplication, restore, compare, and retention."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from core.exceptions import ConflictError
from files.services import FileService
from versioning.models import FileVersion, VersionRetentionPolicy
from versioning.services import VersionService


@pytest.mark.django_db
class TestVersionService:
    def test_upload_new_version_and_identical_hash_detection(self, editor_user):
        v1_file = SimpleUploadedFile("spec.txt", b"version 1 content")
        record = FileService.upload_file(owner=editor_user, uploaded_file=v1_file)
        assert record.current_version_number == 1

        # Identical content should raise ConflictError
        with pytest.raises(ConflictError):
            VersionService.upload_new_version(
                user=editor_user,
                file_record=record,
                uploaded_file=SimpleUploadedFile("spec.txt", b"version 1 content"),
            )

        # Changed content creates v2
        v2 = VersionService.upload_new_version(
            user=editor_user,
            file_record=record,
            uploaded_file=SimpleUploadedFile("spec.txt", b"version 2 updated content"),
            comment="Added section 2",
        )
        assert v2.version_number == 2
        assert v2.is_current is True
        record.refresh_from_db()
        assert record.current_version_number == 2

    def test_restore_previous_version_and_compare(self, editor_user):
        record = FileService.upload_file(
            owner=editor_user, uploaded_file=SimpleUploadedFile("doc.txt", b"alpha")
        )
        VersionService.upload_new_version(
            user=editor_user,
            file_record=record,
            uploaded_file=SimpleUploadedFile("doc.txt", b"alpha beta gamma"),
        )
        cmp_data = VersionService.compare_versions(editor_user, record, 1, 2)
        assert cmp_data["identical_content"] is False
        assert cmp_data["size_delta_bytes"] > 0

        restored = VersionService.restore_version(editor_user, record, 1)
        assert restored.version_number == 3
        assert restored.sha256_checksum == FileVersion.objects.get(file=record, version_number=1).sha256_checksum

    def test_retention_policy_prunes_oldest_versions(self, editor_user):
        VersionRetentionPolicy.objects.create(name="Max2", max_versions_per_file=2, is_active=True)
        record = FileService.upload_file(
            owner=editor_user, uploaded_file=SimpleUploadedFile("log.txt", b"v1")
        )
        VersionService.upload_new_version(
            user=editor_user, file_record=record, uploaded_file=SimpleUploadedFile("log.txt", b"v2")
        )
        VersionService.upload_new_version(
            user=editor_user, file_record=record, uploaded_file=SimpleUploadedFile("log.txt", b"v3")
        )
        assert FileVersion.objects.filter(file=record).count() == 2

    def test_version_api_endpoints(self, auth_api_client, editor_user):
        record = FileService.upload_file(
            owner=editor_user, uploaded_file=SimpleUploadedFile("api.txt", b"first")
        )
        up = auth_api_client.post(
            f"/versioning/api/{record.id}/",
            {"file": SimpleUploadedFile("api.txt", b"second"), "comment": "v2"},
            format="multipart",
        )
        assert up.status_code == 201
        lst = auth_api_client.get(f"/versioning/api/{record.id}/")
        assert lst.status_code == 200
        assert len(lst.data) == 2
        cmp_resp = auth_api_client.get(f"/versioning/api/{record.id}/compare/?v1=1&v2=2")
        assert cmp_resp.status_code == 200
        dl = auth_api_client.get(f"/versioning/api/{record.id}/1/download/")
        assert dl.status_code == 200
