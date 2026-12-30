"""Controlled local filesystem storage engine for CloudVault (zero external APIs)."""
from __future__ import annotations

import shutil
import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO, Iterator

from django.conf import settings

from core.exceptions import ResourceNotFoundError
from core.utils import atomic_write_stream
from core.validators import ensure_safe_path


class BaseStorageAdapter(ABC):
    """Abstract storage adapter interface for CloudVault."""

    @abstractmethod
    def save_stream(self, owner_id, file_obj: BinaryIO, extension: str = "") -> tuple[str, str, int]:
        """Persist stream and return (relative_storage_path, sha256_hex, size_bytes)."""

    @abstractmethod
    def resolve_path(self, storage_path: str) -> Path:
        """Resolve a relative storage path to a safe local Path."""

    @abstractmethod
    def open_stream(self, storage_path: str, chunk_size: int = 65536) -> Iterator[bytes]:
        """Yield file chunks safely."""

    @abstractmethod
    def delete_object(self, storage_path: str) -> bool:
        """Remove a stored object from disk."""


class LocalStorageEngine(BaseStorageAdapter):
    """Stores file payloads in sharded subdirectories under MEDIA_STORAGE_ROOT."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or settings.MEDIA_STORAGE_ROOT).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _build_relative_path(self, owner_id, extension: str = "") -> str:
        uid = uuid.uuid4().hex
        shard = uid[:2]
        ext = extension if extension.startswith(".") else (f".{extension}" if extension else "")
        return f"users/{owner_id}/{shard}/{uid}{ext}"

    def resolve_path(self, storage_path: str) -> Path:
        candidate = self.root / storage_path
        return ensure_safe_path(self.root, candidate)

    def save_stream(self, owner_id, file_obj: BinaryIO, extension: str = "") -> tuple[str, str, int]:
        rel_path = self._build_relative_path(owner_id, extension)
        dest = self.resolve_path(rel_path)
        sha256, size_bytes = atomic_write_stream(file_obj, dest)
        return rel_path, sha256, size_bytes

    def copy_object(self, source_storage_path: str, target_owner_id, extension: str = "") -> str:
        src = self.resolve_path(source_storage_path)
        if not src.exists():
            raise ResourceNotFoundError("Source file payload not found on local storage.")
        rel_path = self._build_relative_path(target_owner_id, extension)
        dst = self.resolve_path(rel_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return rel_path

    def open_stream(self, storage_path: str, chunk_size: int = 65536) -> Iterator[bytes]:
        target = self.resolve_path(storage_path)
        if not target.exists():
            raise ResourceNotFoundError("File payload not found on local storage.")
        with open(target, "rb") as fh:
            while True:
                chunk = fh.read(chunk_size)
                if not chunk:
                    break
                yield chunk

    def read_bytes(self, storage_path: str) -> bytes:
        target = self.resolve_path(storage_path)
        if not target.exists():
            raise ResourceNotFoundError("File payload not found on local storage.")
        return target.read_bytes()

    def delete_object(self, storage_path: str) -> bool:
        target = self.resolve_path(storage_path)
        if target.exists():
            target.unlink()
            return True
        return False


storage_engine = LocalStorageEngine()
