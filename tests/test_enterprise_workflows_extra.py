"""Additional integration tests for chunked uploads, version diffing, and compliance retention."""

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from core.exceptions import ValidationError
from files.chunked_upload import ChunkedUploadService
from files.models import FileTag
from files.services import FileService
from security.retention import ComplianceRetentionService
from versioning.diff_engine import VersionDiffEngine
from versioning.services import VersionService

User = get_user_model()


@pytest.mark.django_db
@pytest.mark.parametrize("bad_id", ["", "../escape", "a/b", "a\\b"])
def test_chunked_upload_rejects_invalid_session_ids(tmp_path, bad_id):
    user = User.objects.create_user(
        username=f"u_{abs(hash(bad_id))}",
        email=f"u_{abs(hash(bad_id))}@example.com",
        password="StrongPassword123!",
    )
    service = ChunkedUploadService(staging_root=tmp_path / "staging")
    with pytest.raises(ValidationError):
        service.get_status(user, bad_id)


@pytest.mark.django_db
def test_chunked_upload_rejects_out_of_range_chunk_index(tmp_path):
    user = User.objects.create_user(
        username="oob_chunk",
        email="oob@example.com",
        password="StrongPassword123!",
    )
    service = ChunkedUploadService(staging_root=tmp_path / "staging")
    session = service.initiate_session(user, "doc.txt", total_size=10, total_chunks=2)
    with pytest.raises(ValidationError):
        service.upload_chunk(user, session.upload_id, 2, b"12345")
    with pytest.raises(ValidationError):
        service.upload_chunk(user, session.upload_id, -1, b"12345")


@pytest.mark.django_db
def test_version_diff_rejects_different_files():
    user = User.objects.create_user(
        username="diff_cross",
        email="diff_cross@example.com",
        password="StrongPassword123!",
    )
    r1 = FileService.upload_file(owner=user, uploaded_file=SimpleUploadedFile("a.txt", b"a"))
    r2 = FileService.upload_file(owner=user, uploaded_file=SimpleUploadedFile("b.txt", b"b"))
    with pytest.raises(ValidationError):
        VersionDiffEngine.compare_versions(r1.versions.first(), r2.versions.first())


@pytest.mark.django_db
def test_version_diff_binary_file_returns_metadata_only():
    user = User.objects.create_user(
        username="diff_bin",
        email="diff_bin@example.com",
        password="StrongPassword123!",
    )
    r1 = FileService.upload_file(owner=user, uploaded_file=SimpleUploadedFile("img.png", b"\x89PNG\r\n\x1a\n1"))
    v1 = r1.versions.first()
    v2 = VersionService.upload_new_version(user=user, file_record=r1, uploaded_file=SimpleUploadedFile("img.png", b"\x89PNG\r\n\x1a\n123"))
    diff = VersionDiffEngine.compare_versions(v1, v2)
    assert diff.is_text is False
    assert diff.unified_diff == []
    assert "file_size" in diff.metadata_changes


@pytest.mark.django_db
@pytest.mark.parametrize("tag_name", ["legal-hold", "compliance-hold", "audit-freeze"])
def test_all_legal_hold_tags_block_purge(tag_name):
    user = User.objects.create_user(
        username=f"hold_{tag_name}",
        email=f"hold_{tag_name}@example.com",
        password="StrongPassword123!",
    )
    record = FileService.upload_file(owner=user, uploaded_file=SimpleUploadedFile("audit.txt", b"data"))
    FileTag.objects.create(file=record, name=tag_name)
    decision = ComplianceRetentionService.evaluate_purge_eligibility(record)
    assert decision.can_purge is False
    assert tag_name in decision.reasons[0]
