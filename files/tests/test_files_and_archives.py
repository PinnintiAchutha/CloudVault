"""Tests for FileService, FileOperationsService, ArchiveService, and FileViewSet."""
from __future__ import annotations

import io
import zipfile

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from core.exceptions import PermissionDeniedError, SecurityViolationError
from files.archives import ArchiveService
from files.models import Favorite, FileRecord, FileTag
from files.operations import FileOperationsService
from files.services import FileService
from folders.services import FolderService


@pytest.mark.django_db
class TestFileServiceAndOperations:
    def test_upload_and_download_text_file(self, editor_user, sample_text_file):
        record = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        assert record.name == "notes.txt"
        assert record.extracted_metadata.word_count >= 4

        path, rec = FileService.prepare_download(editor_user, record)
        assert path.exists()
        assert rec.access_count == 1

    def test_upload_png_extracts_dimensions(self, editor_user, sample_png_bytes):
        img_file = SimpleUploadedFile("logo.png", sample_png_bytes, content_type="image/png")
        record = FileService.upload_file(owner=editor_user, uploaded_file=img_file)
        assert record.extracted_metadata.width == 64
        assert record.extracted_metadata.height == 48

    def test_unauthorized_user_cannot_download(self, editor_user, second_user, sample_text_file):
        record = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        with pytest.raises(PermissionDeniedError):
            FileService.prepare_download(second_user, record)

    def test_rename_move_copy_and_transfer_ownership(self, editor_user, second_user, sample_text_file):
        folder = FolderService.create_folder(owner=editor_user, name="Target")
        record = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)

        FileOperationsService.rename_file(editor_user, record, "renamed.txt")
        assert record.name == "renamed.txt"

        FileOperationsService.move_file(editor_user, record, folder)
        assert record.folder_id == folder.id

        copied = FileOperationsService.copy_file(editor_user, record, folder)
        assert copied.id != record.id
        assert copied.sha256_checksum == record.sha256_checksum

        FileOperationsService.transfer_ownership(editor_user, record, second_user)
        record.refresh_from_db()
        assert record.owner_id == second_user.id

    def test_tags_and_favorites(self, editor_user, sample_text_file):
        record = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        FileOperationsService.add_tag(editor_user, record, "Q4-Report")
        assert FileTag.objects.filter(file=record, name="q4-report").exists()
        FileOperationsService.remove_tag(editor_user, record, "q4-report")
        assert not FileTag.objects.filter(file=record).exists()

        assert FileOperationsService.toggle_favorite(editor_user, record) is True
        assert Favorite.objects.filter(user=editor_user, file=record).exists()

    def test_bulk_zip_creation_and_safe_extraction(self, editor_user):
        f1 = FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile("one.txt", b"hello"))
        f2 = FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile("two.txt", b"world"))
        buf = ArchiveService.create_zip_buffer(editor_user, [f1.id, f2.id])
        zip_upload = SimpleUploadedFile("bundle.zip", buf.getvalue(), content_type="application/zip")
        zip_rec = FileService.upload_file(owner=editor_user, uploaded_file=zip_upload)

        dest_folder = FolderService.create_folder(owner=editor_user, name="Extracted")
        extracted = ArchiveService.extract_zip_file(editor_user, zip_rec, target_folder=dest_folder)
        assert len(extracted) == 2

    def test_zip_slip_attack_blocked_on_extract(self, editor_user):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("../../evil.txt", b"malicious")
        evil_zip = SimpleUploadedFile("evil.zip", buf.getvalue(), content_type="application/zip")
        zip_rec = FileService.upload_file(owner=editor_user, uploaded_file=evil_zip)
        with pytest.raises(SecurityViolationError):
            ArchiveService.extract_zip_file(editor_user, zip_rec)

    def test_file_api_upload_download_and_bulk(self, auth_api_client):
        up = auth_api_client.post(
            "/files/api/items/",
            {"files": SimpleUploadedFile("api.txt", b"api payload")},
            format="multipart",
        )
        assert up.status_code == 201
        fid = up.data["id"]

        dl = auth_api_client.get(f"/files/api/items/{fid}/download/")
        assert dl.status_code == 200

        bulk = auth_api_client.post("/files/api/items/bulk_download/", {"file_ids": [fid]}, format="json")
        assert bulk.status_code == 200
        assert bulk["Content-Type"] == "application/zip"
