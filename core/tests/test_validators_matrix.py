"""Parametrized matrix tests for core validators, extensions, MIME types, and formatting."""
from __future__ import annotations

import pytest

from core.constants import ALL_PREVIEWABLE_EXTENSIONS, BLOCKED_EXTENSIONS, FILE_CATEGORIES
from core.exceptions import SecurityViolationError, ValidationError
from core.utils import categorize_extension, detect_mime_type, format_bytes
from core.validators import (
    sanitize_filename,
    validate_file_extension,
    validate_file_size,
    validate_folder_name,
    validate_zip_entry_name,
)


@pytest.mark.parametrize("ext", sorted(BLOCKED_EXTENSIONS))
def test_all_blocked_extensions_rejected(ext):
    with pytest.raises(SecurityViolationError):
        validate_file_extension(f"payload{ext}")


@pytest.mark.parametrize("ext", sorted(ALL_PREVIEWABLE_EXTENSIONS - BLOCKED_EXTENSIONS))
def test_all_previewable_extensions_allowed(ext):
    assert validate_file_extension(f"document{ext}") == ext


@pytest.mark.parametrize(
    "ext,expected_cat",
    [(ext, cat) for cat, exts in FILE_CATEGORIES.items() for ext in sorted(exts)],
)
def test_all_file_categories_mapped(ext, expected_cat):
    assert categorize_extension(ext) == expected_cat


@pytest.mark.parametrize(
    "size_bytes,expected_suffix",
    [
        (0, "B"),
        (500, "B"),
        (1024, "KB"),
        (1024 * 1024, "MB"),
        (1024 * 1024 * 1024, "GB"),
        (1024 * 1024 * 1024 * 1024, "TB"),
    ],
)
def test_format_bytes_scales(size_bytes, expected_suffix):
    assert format_bytes(size_bytes).endswith(expected_suffix)


@pytest.mark.parametrize(
    "folder_name",
    ["Projects", "Finance 2026", "Q1_Reports", "HR-Docs", "Team.Alpha"],
)
def test_valid_folder_names_accepted(folder_name):
    assert validate_folder_name(folder_name) == folder_name


@pytest.mark.parametrize(
    "bad_folder",
    ["", "   ", "../up", "a/b", "a\\b", "bad<name", "bad>name", "bad:name", "bad|name", "CON", "NUL", "COM1"],
)
def test_invalid_folder_names_rejected(bad_folder):
    with pytest.raises((ValidationError, SecurityViolationError)):
        validate_folder_name(bad_folder)


@pytest.mark.parametrize(
    "filename",
    ["report.pdf", "data.csv", "sheet.xlsx", "photo.png", "notes.md", "archive.zip"],
)
def test_mime_detection_and_sanitization(filename):
    assert sanitize_filename(filename) == filename
    assert "/" in detect_mime_type(filename)


@pytest.mark.parametrize("size", [0, 1, 1024, 10_000_000])
def test_validate_file_size_within_limit(size):
    assert validate_file_size(size, max_bytes=20_000_000) == size


@pytest.mark.parametrize(
    "entry",
    ["a.txt", "dir/b.txt", "dir/sub/c.pdf", "2026/Q1/report.csv"],
)
def test_valid_zip_entries(entry):
    assert validate_zip_entry_name(entry) == entry
