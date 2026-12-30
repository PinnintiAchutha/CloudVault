"""Parametrized tests for SHA-256 integrity, safe path resolution, and user/auth edge cases."""
from __future__ import annotations

import hashlib
import io
from pathlib import Path

import pytest

from core.exceptions import SecurityViolationError
from core.utils import (
    atomic_write_stream,
    compute_sha256_bytes,
    compute_sha256_file,
    compute_sha256_stream,
)
from core.validators import ensure_safe_path


@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b"a",
        b"cloudvault",
        b"\x00\x01\x02\x03\xff\xfe",
        b"x" * 1024,
        b"y" * 65536,
        b"z" * 131072,
        "unicode-data-résumé-日本語".encode("utf-8"),
    ],
    ids=["empty", "1b", "word", "binary", "1kb", "64kb", "128kb", "unicode"],
)
def test_sha256_consistency_across_bytes_stream_and_disk(tmp_path: Path, payload: bytes):
    expected = hashlib.sha256(payload).hexdigest()
    assert compute_sha256_bytes(payload) == expected

    digest, size = compute_sha256_stream(io.BytesIO(payload))
    assert digest == expected
    assert size == len(payload)

    dest = tmp_path / "obj.bin"
    w_digest, w_size = atomic_write_stream(io.BytesIO(payload), dest)
    assert w_digest == expected
    assert w_size == len(payload)
    assert compute_sha256_file(dest) == expected


@pytest.mark.parametrize(
    "rel_path",
    [
        "a.txt",
        "users/1/file.pdf",
        "users/abc/def/image.png",
        "backups/2026/nightly.zip",
        "temp/chunk_001.part",
    ],
)
def test_ensure_safe_path_accepts_contained_paths(tmp_path: Path, rel_path: str):
    resolved = ensure_safe_path(tmp_path, tmp_path / rel_path)
    assert str(resolved).startswith(str(tmp_path.resolve()))


@pytest.mark.parametrize(
    "escape_path",
    [
        "../outside.txt",
        "../../etc/passwd",
        "a/../../outside.txt",
        "a/b/../../../secret",
        "../sibling/file.bin",
    ],
)
def test_ensure_safe_path_blocks_traversal(tmp_path: Path, escape_path: str):
    base = tmp_path / "storage"
    base.mkdir(exist_ok=True)
    with pytest.raises(SecurityViolationError):
        ensure_safe_path(base, base / escape_path)


@pytest.mark.parametrize("token_len", [16, 24, 32, 48, 64])
def test_generate_secure_token_lengths(token_len: int):
    from core.utils import generate_secure_token

    tok = generate_secure_token(token_len)
    assert isinstance(tok, str)
    assert len(tok) >= token_len


@pytest.mark.django_db
@pytest.mark.parametrize(
    "username",
    ["alice_01", "bob.smith", "charlie-dev", "dana_qa", "eve_sec", "frank_ops"],
)
def test_user_registration_valid_usernames(username: str):
    from authentication.services import AuthService

    user = AuthService.register_user(
        username=username,
        email=f"{username}@cloudvault.local",
        password="EnterprisePassword!2026",
    )
    assert user.username == username
    assert user.profile is not None
    assert user.preferences is not None
