"""Tests for CloudVault security and input validators."""
from __future__ import annotations

from pathlib import Path

import pytest

from core.exceptions import SecurityViolationError, ValidationError
from core.validators import (
    ensure_safe_path,
    sanitize_filename,
    validate_file_extension,
    validate_file_size,
    validate_folder_name,
    validate_zip_entry_name,
)


class TestSanitizeFilename:
    def test_valid_simple_filename(self):
        assert sanitize_filename("report_2026.pdf") == "report_2026.pdf"

    def test_strips_directory_prefix(self):
        assert sanitize_filename("/tmp/uploads/notes.txt") == "notes.txt"

    def test_rejects_empty_filename(self):
        with pytest.raises(ValidationError):
            sanitize_filename("")

    def test_rejects_null_byte(self):
        with pytest.raises(SecurityViolationError):
            sanitize_filename("evil\x00.pdf")

    def test_rejects_path_traversal_unix(self):
        with pytest.raises(SecurityViolationError):
            sanitize_filename("../../etc/passwd")

    def test_rejects_path_traversal_windows(self):
        with pytest.raises(SecurityViolationError):
            sanitize_filename("..\\..\\Windows\\System32\\cmd.exe")

    def test_replaces_invalid_characters(self):
        assert sanitize_filename('my<file>:name"test?.txt') == "my_file__name_test_.txt"

    def test_rejects_reserved_windows_names(self):
        for reserved in ("CON.txt", "NUL", "COM1.pdf", "LPT1.doc"):
            with pytest.raises(ValidationError):
                sanitize_filename(reserved)

    def test_truncates_long_filename_preserving_extension(self):
        long_name = "a" * 300 + ".docx"
        result = sanitize_filename(long_name)
        assert len(result) <= 255
        assert result.endswith(".docx")


class TestFolderAndExtensionValidators:
    def test_valid_folder_name(self):
        assert validate_folder_name("Finance Q4") == "Finance Q4"

    def test_rejects_folder_traversal(self):
        with pytest.raises(SecurityViolationError):
            validate_folder_name("../secret")

    def test_rejects_folder_slash(self):
        with pytest.raises(SecurityViolationError):
            validate_folder_name("a/b")

    def test_rejects_reserved_folder_name(self):
        with pytest.raises(ValidationError):
            validate_folder_name("CON")

    def test_rejects_blocked_executable_extensions(self):
        for ext_file in ("payload.exe", "script.bat", "macro.ps1", "shell.sh"):
            with pytest.raises(SecurityViolationError):
                validate_file_extension(ext_file)

    def test_allows_safe_document_extensions(self):
        for safe_file in ("doc.pdf", "sheet.xlsx", "photo.png", "notes.md"):
            assert validate_file_extension(safe_file) == Path(safe_file).suffix


class TestSizeAndPathGuards:
    def test_valid_file_size(self):
        assert validate_file_size(1024, max_bytes=2048) == 1024

    def test_negative_file_size_rejected(self):
        with pytest.raises(ValidationError):
            validate_file_size(-1)

    def test_oversized_file_rejected(self):
        with pytest.raises(ValidationError):
            validate_file_size(5000, max_bytes=1000)

    def test_ensure_safe_path_allows_child(self, tmp_path: Path):
        child = tmp_path / "user1" / "doc.pdf"
        resolved = ensure_safe_path(tmp_path, child)
        assert resolved == child.resolve()

    def test_ensure_safe_path_blocks_escape(self, tmp_path: Path):
        escape = tmp_path / ".." / "outside.txt"
        with pytest.raises(SecurityViolationError):
            ensure_safe_path(tmp_path, escape)

    def test_zip_entry_validation_allows_nested(self):
        assert validate_zip_entry_name("docs/2026/summary.pdf") == "docs/2026/summary.pdf"

    def test_zip_entry_validation_blocks_zip_slip(self):
        with pytest.raises(SecurityViolationError):
            validate_zip_entry_name("../../evil.txt")

    def test_zip_entry_validation_blocks_absolute(self):
        with pytest.raises(SecurityViolationError):
            validate_zip_entry_name("/etc/shadow")
