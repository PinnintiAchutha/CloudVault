"""Tests for ChunkedUploadService."""

import hashlib
import pytest
from django.contrib.auth import get_user_model

from core.exceptions import CloudVaultError, ValidationError
from files.chunked_upload import ChunkedUploadService

User = get_user_model()


@pytest.mark.django_db
def test_chunked_upload_full_lifecycle(tmp_path):
    user = User.objects.create_user(
        username="chunker",
        email="chunker@example.com",
        password="StrongPassword123!",
    )
    service = ChunkedUploadService(staging_root=tmp_path / "staging")
    part0 = b"Hello "
    part1 = b"CloudVault!"
    total = len(part0) + len(part1)

    session = service.initiate_session(user, "report.txt", total_size=total, total_chunks=2)
    assert not session.is_complete

    service.upload_chunk(
        user,
        session.upload_id,
        0,
        part0,
        expected_sha256=hashlib.sha256(part0).hexdigest(),
    )
    status = service.get_status(user, session.upload_id)
    assert status["received_chunks"] == [0]
    assert status["is_complete"] is False

    service.upload_chunk(user, session.upload_id, 1, part1)
    status = service.get_status(user, session.upload_id)
    assert status["is_complete"] is True

    record = service.finalize_session(user, session.upload_id)
    assert record.name == "report.txt"
    assert record.file_size == total
    assert record.sha256_checksum == hashlib.sha256(part0 + part1).hexdigest()


@pytest.mark.django_db
def test_chunked_upload_checksum_mismatch_and_abort(tmp_path):
    user = User.objects.create_user(
        username="chunker2",
        email="chunker2@example.com",
        password="StrongPassword123!",
    )
    service = ChunkedUploadService(staging_root=tmp_path / "staging")
    session = service.initiate_session(user, "notes.txt", total_size=10, total_chunks=2)

    with pytest.raises(ValidationError):
        service.upload_chunk(user, session.upload_id, 0, b"12345", expected_sha256="0" * 64)

    with pytest.raises(ValidationError):
        service.finalize_session(user, session.upload_id)

    service.abort_session(user, session.upload_id)
    with pytest.raises(CloudVaultError):
        service.get_status(user, session.upload_id)


@pytest.mark.django_db
def test_chunked_upload_cross_user_isolation(tmp_path):
    u1 = User.objects.create_user(username="cu1", email="cu1@example.com", password="StrongPassword123!")
    u2 = User.objects.create_user(username="cu2", email="cu2@example.com", password="StrongPassword123!")
    service = ChunkedUploadService(staging_root=tmp_path / "staging")
    session = service.initiate_session(u1, "secret.txt", total_size=5, total_chunks=1)

    with pytest.raises(ValidationError):
        service.upload_chunk(u2, session.upload_id, 0, b"abcde")
