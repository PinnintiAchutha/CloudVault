"""Security and input validators for filenames, paths, sizes, and extensions."""
from __future__ import annotations

import os
import re
from pathlib import Path

from django.conf import settings

from core.constants import BLOCKED_EXTENSIONS
from core.exceptions import SecurityViolationError, ValidationError

_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED_WINDOWS_NAMES = frozenset({
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
})


def sanitize_filename(filename: str) -> str:
    """
    Validate and sanitize an uploaded filename.

    Strips directory components, rejects traversal sequences, null bytes,
    reserved OS names, and empty names.
    """
    if not filename or not isinstance(filename, str):
        raise ValidationError("Filename cannot be empty.")

    if "\x00" in filename:
        raise SecurityViolationError("Null byte detected in filename.")

    # Reject explicit path traversal attempts before stripping
    normalized = filename.replace("\\", "/")
    if ".." in normalized.split("/"):
        raise SecurityViolationError("Path traversal sequence detected in filename.")

    # Take only the basename
    basename = os.path.basename(normalized).strip()
    if not basename or basename in (".", ".."):
        raise ValidationError("Invalid filename.")

    # Replace disallowed control/filesystem characters
    cleaned = _INVALID_FILENAME_CHARS.sub("_", basename).strip(". ")
    if not cleaned:
        raise ValidationError("Filename contains no valid characters.")

    stem = Path(cleaned).stem.upper()
    if stem in _RESERVED_WINDOWS_NAMES:
        raise ValidationError(f"Filename '{cleaned}' uses a reserved system name.")

    if len(cleaned) > 255:
        ext = Path(cleaned).suffix
        cleaned = cleaned[: 255 - len(ext)] + ext

    return cleaned


def validate_folder_name(name: str) -> str:
    """Validate and sanitize a folder name."""
    if not name or not isinstance(name, str):
        raise ValidationError("Folder name cannot be empty.")
    cleaned = name.strip()
    if not cleaned:
        raise ValidationError("Folder name cannot be empty.")
    if "\x00" in cleaned or "/" in cleaned or "\\" in cleaned or ".." in cleaned:
        raise SecurityViolationError("Invalid characters or traversal sequence in folder name.")
    if _INVALID_FILENAME_CHARS.search(cleaned):
        raise ValidationError("Folder name contains invalid characters.")
    if cleaned in (".", ".."):
        raise ValidationError("Folder name cannot be '.' or '..'.")
    if cleaned.upper() in _RESERVED_WINDOWS_NAMES:
        raise ValidationError(f"Folder name '{cleaned}' uses a reserved system name.")
    if len(cleaned) > 150:
        raise ValidationError("Folder name cannot exceed 150 characters.")
    return cleaned


def validate_file_extension(filename: str, blocked: frozenset[str] | None = None) -> str:
    """Validate that the file extension is not in the blocked executable list."""
    ext = Path(filename).suffix.lower()
    blocked_set = blocked if blocked is not None else BLOCKED_EXTENSIONS
    if ext in blocked_set:
        raise SecurityViolationError(
            f"File extension '{ext}' is blocked by security policy."
        )
    return ext


def validate_file_size(size_bytes: int, max_bytes: int | None = None) -> int:
    """Validate that file size is non-negative and within configured upload limits."""
    if size_bytes < 0:
        raise ValidationError("File size cannot be negative.")
    limit = max_bytes if max_bytes is not None else settings.CLOUDVAULT_MAX_UPLOAD_BYTES
    if size_bytes > limit:
        raise ValidationError(
            f"File size ({size_bytes} bytes) exceeds maximum allowed ({limit} bytes)."
        )
    return size_bytes


def ensure_safe_path(base_dir: Path, target_path: Path) -> Path:
    """
    Resolve target_path and verify it resides strictly inside base_dir.

    Prevents directory traversal attacks.
    """
    base_resolved = base_dir.resolve()
    target_resolved = target_path.resolve()
    try:
        target_resolved.relative_to(base_resolved)
    except ValueError as exc:
        raise SecurityViolationError(
            f"Path traversal attempt blocked: '{target_path}' escapes '{base_dir}'."
        ) from exc
    return target_resolved


def validate_zip_entry_name(entry_name: str) -> str:
    """Validate a ZIP archive member path against Zip Slip attacks."""
    if not entry_name or "\x00" in entry_name:
        raise SecurityViolationError("Invalid ZIP entry path.")
    normalized = entry_name.replace("\\", "/")
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        raise SecurityViolationError(f"Absolute path in ZIP entry blocked: {entry_name}")
    parts = [p for p in normalized.split("/") if p]
    if any(p == ".." for p in parts):
        raise SecurityViolationError(f"Path traversal in ZIP entry blocked: {entry_name}")
    return "/".join(parts)
