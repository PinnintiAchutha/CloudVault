"""Local chunked and resumable file upload engine with SHA-256 verification."""

from __future__ import annotations

import hashlib
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile

from core.exceptions import QuotaExceededError, StorageError, ValidationError
from core.validators import validate_file_extension, validate_safe_filename


@dataclass
class ChunkUploadSession:
    """Represents an in-progress local chunked upload session."""

    upload_id: str
    user_id: str
    filename: str
    total_size: int
    total_chunks: int
    received_chunks: List[int]
    temp_dir: Path

    @property
    def is_complete(self) -> bool:
        """Return True when all expected chunk indices have been received."""
        return len(set(self.received_chunks)) == self.total_chunks


class ChunkedUploadService:
    """Manages chunked/resumable uploads using local temporary storage."""

    def __init__(self, staging_root: Optional[Path] = None) -> None:
        base = Path(
            staging_root
            or getattr(settings, "MEDIA_STORAGE_ROOT", Path(settings.BASE_DIR) / "media_storage")
        )
        self.staging_root = base / "_chunk_staging"
        self.staging_root.mkdir(parents=True, exist_ok=True)

    def _session_dir(self, upload_id: str) -> Path:
        if not upload_id or "/" in upload_id or "\\" in upload_id or ".." in upload_id:
            raise ValidationError("Invalid upload session identifier.")
        return self.staging_root / upload_id

    def initiate_session(
        self,
        user,
        filename: str,
        total_size: int,
        total_chunks: int,
    ) -> ChunkUploadSession:
        """Validate filename, extension, and quota, then create a staging directory."""
        validate_safe_filename(filename)
        validate_file_extension(filename)
        if total_size < 0 or total_chunks <= 0:
            raise ValidationError("total_size must be >= 0 and total_chunks must be > 0.")

        from storage.services import StorageService

        if not StorageService.has_available_quota(user, total_size):
            raise QuotaExceededError("Insufficient storage quota for chunked upload.")

        upload_id = uuid.uuid4().hex
        session_dir = self._session_dir(upload_id)
        session_dir.mkdir(parents=True, exist_ok=True)
        meta_path = session_dir / "session.meta"
        meta_path.write_text(
            f"{user.id}\n{filename}\n{total_size}\n{total_chunks}\n",
            encoding="utf-8",
        )
        return ChunkUploadSession(
            upload_id=upload_id,
            user_id=str(user.id),
            filename=filename,
            total_size=total_size,
            total_chunks=total_chunks,
            received_chunks=[],
            temp_dir=session_dir,
        )

    def _load_session(self, user, upload_id: str) -> ChunkUploadSession:
        session_dir = self._session_dir(upload_id)
        meta_path = session_dir / "session.meta"
        if not meta_path.exists():
            raise StorageError("Upload session does not exist.")
        lines = meta_path.read_text(encoding="utf-8").splitlines()
        if len(lines) < 4:
            raise StorageError("Corrupted upload session metadata.")
        owner_id, filename, total_size, total_chunks = (
            lines[0],
            lines[1],
            int(lines[2]),
            int(lines[3]),
        )
        if str(user.id) != owner_id:
            raise ValidationError("You do not own this upload session.")
        received = sorted(
            int(p.stem.replace("chunk_", ""))
            for p in session_dir.glob("chunk_*.part")
        )
        return ChunkUploadSession(
            upload_id=upload_id,
            user_id=owner_id,
            filename=filename,
            total_size=total_size,
            total_chunks=total_chunks,
            received_chunks=received,
            temp_dir=session_dir,
        )

    def upload_chunk(
        self,
        user,
        upload_id: str,
        chunk_index: int,
        data: bytes,
        expected_sha256: Optional[str] = None,
    ) -> ChunkUploadSession:
        """Persist a single chunk and optionally verify its SHA-256 digest."""
        session = self._load_session(user, upload_id)
        if chunk_index < 0 or chunk_index >= session.total_chunks:
            raise ValidationError("Chunk index out of range.")
        if expected_sha256:
            actual = hashlib.sha256(data).hexdigest()
            if actual.lower() != expected_sha256.lower():
                raise ValidationError("Chunk SHA-256 checksum mismatch.")

        chunk_path = session.temp_dir / f"chunk_{chunk_index:06d}.part"
        chunk_path.write_bytes(data)
        return self._load_session(user, upload_id)

    def finalize_session(
        self,
        user,
        upload_id: str,
        folder=None,
    ):
        """Assemble all chunks in order and create a FileRecord via FileService."""
        session = self._load_session(user, upload_id)
        if not session.is_complete:
            raise ValidationError("Cannot finalize incomplete chunked upload.")

        assembled = bytearray()
        for idx in range(session.total_chunks):
            chunk_path = session.temp_dir / f"chunk_{idx:06d}.part"
            if not chunk_path.exists():
                raise StorageError(f"Missing chunk {idx}.")
            assembled.extend(chunk_path.read_bytes())

        if len(assembled) != session.total_size:
            raise ValidationError(
                f"Assembled size {len(assembled)} does not match expected {session.total_size}."
            )

        from files.services import FileService

        uploaded_file = SimpleUploadedFile(session.filename, bytes(assembled))
        record = FileService.upload_file(user=user, uploaded_file=uploaded_file, folder=folder)
        shutil.rmtree(session.temp_dir, ignore_errors=True)
        return record

    def abort_session(self, user, upload_id: str) -> None:
        """Clean up an incomplete or cancelled chunked upload session."""
        session = self._load_session(user, upload_id)
        shutil.rmtree(session.temp_dir, ignore_errors=True)

    def get_status(self, user, upload_id: str) -> Dict[str, object]:
        """Return progress summary for a resumable upload session."""
        session = self._load_session(user, upload_id)
        return {
            "upload_id": session.upload_id,
            "filename": session.filename,
            "total_size": session.total_size,
            "total_chunks": session.total_chunks,
            "received_chunks": session.received_chunks,
            "is_complete": session.is_complete,
        }
