"""Preview service coordinating access checks, metadata, and PreviewEngine."""
from __future__ import annotations

from django.utils import timezone

from core.constants import PERM_READ
from files.models import FileRecord
from files.services import FileService
from files.storage_engine import storage_engine
from previews.engine import PreviewEngine


class PreviewService:
    """Service layer for generating document previews with access enforcement."""

    @staticmethod
    def get_file_preview(user, file_record: FileRecord, page: int = 1) -> dict:
        FileService.assert_file_access(user, file_record, required=PERM_READ)
        disk_path = storage_engine.resolve_path(file_record.storage_path)
        preview_data = PreviewEngine.generate_preview(disk_path, file_record.extension, page=page)

        file_record.access_count += 1
        file_record.last_accessed_at = timezone.now()
        file_record.save(update_fields=["access_count", "last_accessed_at"])

        return {
            "file_id": str(file_record.id),
            "filename": file_record.name,
            "extension": file_record.extension,
            "mime_type": file_record.mime_type,
            "size_display": file_record.size_display,
            "sha256_checksum": file_record.sha256_checksum,
            "preview": preview_data,
        }
