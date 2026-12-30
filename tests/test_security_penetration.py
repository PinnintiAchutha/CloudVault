"""Security penetration tests: path traversal, Zip Slip, IDOR, RBAC, and malicious filenames."""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from core.exceptions import PermissionDeniedError, SecurityViolationError, ValidationError
from core.validators import ensure_safe_path, sanitize_filename, validate_zip_entry_name
from files.archives import ArchiveService
from files.services import FileService
from folders.services import FolderService


@pytest.mark.django_db
class TestSecurityPenetration:
    @pytest.mark.parametrize(
        "malicious_name",
        [
            "../../etc/passwd",
            "..\\..\\Windows\\System32\\drivers\\etc\\hosts",
            "../secret.txt",
            "foo/../../bar.txt",
            "evil\x00.pdf",
            "CON.txt",
            "PRN.doc",
            "AUX",
            "NUL.pdf",
            "COM1.txt",
            "LPT1.xlsx",
            "",
            "   ",
            "..",
            ".",
        ],
    )
    def test_malicious_filenames_rejected(self, malicious_name):
        with pytest.raises((SecurityViolationError, ValidationError)):
            sanitize_filename(malicious_name)

    @pytest.mark.parametrize(
        "zip_entry",
        [
            "../../outside.txt",
            "../escape.sh",
            "/etc/passwd",
            "C:\\Windows\\win.ini",
            "a/b/../../../evil.txt",
            "bad\x00entry.txt",
        ],
    )
    def test_zip_slip_entries_rejected(self, zip_entry):
        with pytest.raises(SecurityViolationError):
            validate_zip_entry_name(zip_entry)

    def test_idor_file_and_folder_access_blocked(self, auth_api_client, editor_user, second_user, sample_text_file):
        # second_user owns a private file and folder
        priv_folder = FolderService.create_folder(owner=second_user, name="Private")
        priv_file = FileService.upload_file(owner=second_user, uploaded_file=sample_text_file, folder=priv_folder)

        # editor_user (auth_api_client) tries to download, rename, delete, or preview
        assert auth_api_client.get(f"/files/api/items/{priv_file.id}/download/").status_code == 403
        assert auth_api_client.post(f"/files/api/items/{priv_file.id}/rename/", {"name": "hacked.txt"}).status_code == 403
        assert auth_api_client.delete(f"/files/api/items/{priv_file.id}/").status_code == 403
        assert auth_api_client.get(f"/previews/api/{priv_file.id}/").status_code == 403

        with pytest.raises(PermissionDeniedError):
            FolderService.rename_folder(editor_user, priv_folder, "HackedFolder")

    def test_storage_engine_blocks_path_escape(self, tmp_path: Path):
        base = tmp_path / "vault"
        base.mkdir()
        with pytest.raises(SecurityViolationError):
            ensure_safe_path(base, base / ".." / "escape.txt")

    def test_zip_bomb_entry_count_limit_enforced(self, editor_user):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            for i in range(260):
                zf.writestr(f"f_{i}.txt", b"x")
        rec = FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("many.zip", buf.getvalue()),
        )
        with pytest.raises(SecurityViolationError):
            ArchiveService.extract_zip_file(editor_user, rec)

    def test_health_endpoint_reports_zero_external_api_keys(self, api_client):
        resp = api_client.get("/health/")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["external_api_keys_required"] is False
