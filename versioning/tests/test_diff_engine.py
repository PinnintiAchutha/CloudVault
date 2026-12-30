"""Tests for VersionDiffEngine."""

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from files.services import FileService
from versioning.diff_engine import VersionDiffEngine
from versioning.services import VersionService

User = get_user_model()


@pytest.mark.django_db
def test_version_diff_text_file():
    user = User.objects.create_user(
        username="diffuser",
        email="diffuser@example.com",
        password="StrongPassword123!",
    )
    f1 = SimpleUploadedFile("readme.txt", b"line one\nline two\n")
    record = FileService.upload_file(owner=user, uploaded_file=f1)
    v1 = record.versions.order_by("version_number").first()

    f2 = SimpleUploadedFile("readme.txt", b"line one\nline two updated\nline three\n")
    v2 = VersionService.upload_new_version(user=user, file_record=record, uploaded_file=f2)

    diff = VersionDiffEngine.compare_versions(v1, v2)
    assert diff.is_text is True
    assert diff.identical_content is False
    assert diff.added_lines == 2
    assert diff.removed_lines == 1
    assert any("+line three" in line for line in diff.unified_diff)
    assert "file_size" in diff.metadata_changes


@pytest.mark.django_db
def test_version_diff_identical_versions():
    user = User.objects.create_user(
        username="diffuser2",
        email="diffuser2@example.com",
        password="StrongPassword123!",
    )
    f1 = SimpleUploadedFile("same.txt", b"unchanged\n")
    record = FileService.upload_file(owner=user, uploaded_file=f1)
    v1 = record.versions.first()

    diff = VersionDiffEngine.compare_versions(v1, v1)
    assert diff.identical_content is True
    assert diff.added_lines == 0
    assert diff.removed_lines == 0
    assert diff.unified_diff == []
