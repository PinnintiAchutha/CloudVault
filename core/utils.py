"""Shared utility functions for CloudVault."""
from __future__ import annotations

import hashlib
import mimetypes
import os
import secrets
import shutil
from pathlib import Path
from typing import BinaryIO

from core.constants import FILE_CATEGORIES

CHUNK_SIZE = 65536  # 64 KB


def compute_sha256_bytes(data: bytes) -> str:
    """Return lowercase hex SHA-256 digest for an in-memory bytes object."""
    return hashlib.sha256(data).hexdigest()


def compute_sha256_stream(file_obj: BinaryIO) -> tuple[str, int]:
    """
    Compute SHA-256 digest and byte count for a binary file-like object.

    Resets stream position to 0 before and after reading when seekable.
    """
    if hasattr(file_obj, "seekable") and file_obj.seekable():
        file_obj.seek(0)
    hasher = hashlib.sha256()
    total_size = 0
    while True:
        chunk = file_obj.read(CHUNK_SIZE)
        if not chunk:
            break
        hasher.update(chunk)
        total_size += len(chunk)
    if hasattr(file_obj, "seekable") and file_obj.seekable():
        file_obj.seek(0)
    return hasher.hexdigest(), total_size


def compute_sha256_file(file_path: Path) -> str:
    """Compute SHA-256 digest of a file on disk using streaming reads."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as fh:
        while True:
            chunk = fh.read(CHUNK_SIZE)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def format_bytes(num_bytes: int | float) -> str:
    """Format a byte count into a human-readable string (e.g. '12.4 MB')."""
    if num_bytes < 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    value = float(num_bytes)
    for unit in units:
        if value < 1024.0 or unit == units[-1]:
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.2f} {unit}"
        value /= 1024.0
    return f"{value:.2f} PB"


def detect_mime_type(filename: str) -> str:
    """Detect MIME type from filename using Python mimetypes with safe fallback."""
    mime_type, _ = mimetypes.guess_type(filename)
    return mime_type or "application/octet-stream"


def categorize_extension(extension: str) -> str:
    """Map a file extension (e.g. '.pdf') to an analytics category."""
    ext = extension.lower()
    for category, extensions in FILE_CATEGORIES.items():
        if ext in extensions:
            return category
    return "other"


def generate_secure_token(length: int = 32) -> str:
    """Generate a URL-safe cryptographic token."""
    return secrets.token_urlsafe(length)


def atomic_write_stream(file_obj: BinaryIO, destination: Path) -> tuple[str, int]:
    """
    Write a binary stream atomically to destination via a temporary sibling file.

    Returns (sha256_hex, total_bytes).
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = destination.with_suffix(destination.suffix + f".tmp.{secrets.token_hex(6)}")
    hasher = hashlib.sha256()
    total_bytes = 0
    try:
        if hasattr(file_obj, "seekable") and file_obj.seekable():
            file_obj.seek(0)
        with open(tmp_path, "wb") as out_fh:
            while True:
                chunk = file_obj.read(CHUNK_SIZE)
                if not chunk:
                    break
                out_fh.write(chunk)
                hasher.update(chunk)
                total_bytes += len(chunk)
        os.replace(tmp_path, destination)
        return hasher.hexdigest(), total_bytes
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def get_client_ip(request) -> str:
    """Extract client IP address safely from Django HttpRequest."""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "127.0.0.1")


def safe_copy_file(src: Path, dst: Path) -> None:
    """Copy a file on disk ensuring destination parent exists."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
