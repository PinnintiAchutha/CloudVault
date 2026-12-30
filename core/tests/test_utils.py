"""Tests for CloudVault core utilities."""
from __future__ import annotations

import io
from pathlib import Path

from core.utils import (
    atomic_write_stream,
    categorize_extension,
    compute_sha256_bytes,
    compute_sha256_file,
    compute_sha256_stream,
    detect_mime_type,
    format_bytes,
    generate_secure_token,
    get_client_ip,
)


class TestHashingAndAtomicWrite:
    def test_sha256_bytes_deterministic(self):
        digest1 = compute_sha256_bytes(b"cloudvault-enterprise")
        digest2 = compute_sha256_bytes(b"cloudvault-enterprise")
        assert digest1 == digest2
        assert len(digest1) == 64

    def test_sha256_stream_resets_position(self):
        stream = io.BytesIO(b"hello world")
        digest, size = compute_sha256_stream(stream)
        assert size == 11
        assert digest == compute_sha256_bytes(b"hello world")
        assert stream.tell() == 0

    def test_atomic_write_stream_and_file_hash(self, tmp_path: Path):
        dest = tmp_path / "nested" / "test.bin"
        payload = b"binary-content-123456"
        digest, size = atomic_write_stream(io.BytesIO(payload), dest)
        assert dest.exists()
        assert size == len(payload)
        assert digest == compute_sha256_file(dest)


class TestFormattingAndMetadata:
    def test_format_bytes_units(self):
        assert format_bytes(0) == "0 B"
        assert format_bytes(512) == "512 B"
        assert format_bytes(1024) == "1.00 KB"
        assert format_bytes(5 * 1024 * 1024) == "5.00 MB"
        assert format_bytes(-5) == "0 B"

    def test_detect_mime_type(self):
        assert detect_mime_type("file.pdf") == "application/pdf"
        assert detect_mime_type("unknown.unknownext123") == "application/octet-stream"

    def test_categorize_extension(self):
        assert categorize_extension(".pdf") == "documents"
        assert categorize_extension(".xlsx") == "spreadsheets"
        assert categorize_extension(".png") == "images"
        assert categorize_extension(".zip") == "archives"
        assert categorize_extension(".xyz") == "other"

    def test_generate_secure_token_unique(self):
        t1 = generate_secure_token()
        t2 = generate_secure_token()
        assert t1 != t2
        assert len(t1) >= 32

    def test_get_client_ip_forwarded(self, rf):
        req = rf.get("/", HTTP_X_FORWARDED_FOR="203.0.113.5, 10.0.0.1")
        assert get_client_ip(req) == "203.0.113.5"

    def test_get_client_ip_direct(self, rf):
        req = rf.get("/")
        assert get_client_ip(req) == "127.0.0.1"
