"""Bulk ZIP archive creation and Zip-Slip-safe extraction."""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction

from core.constants import PERM_DOWNLOAD, PERM_EDIT
from core.exceptions import SecurityViolationError, ValidationError
from core.validators import validate_zip_entry_name
from files.models import FileRecord
from files.services import FileService
from files.storage_engine import storage_engine
from folders.models import Folder
from folders.services import FolderService

MAX_EXTRACT_FILES = 250
MAX_UNCOMPRESSED_BYTES = 512 * 1024 * 1024  # 512 MB


class ArchiveService:
    """Service for creating bulk download ZIPs and safely extracting ZIP archives."""

    @staticmethod
    def create_zip_buffer(user, file_ids: list) -> io.BytesIO:
        """Create an in-memory ZIP archive containing authorized files."""
        files = list(FileRecord.objects.filter(id__in=file_ids))
        if not files:
            raise ValidationError("No valid files selected for archive.")

        buf = io.BytesIO()
        used_names: dict[str, int] = {}
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for f in files:
                FileService.assert_file_access(user, f, required=PERM_DOWNLOAD)
                disk_path = storage_engine.resolve_path(f.storage_path)
                if not disk_path.exists():
                    continue
                arc_name = f.name
                if arc_name in used_names:
                    used_names[arc_name] += 1
                    stem = Path(f.name).stem
                    ext = Path(f.name).suffix
                    arc_name = f"{stem}_{used_names[f.name]}{ext}"
                else:
                    used_names[arc_name] = 0
                zf.write(disk_path, arcname=arc_name)
        buf.seek(0)
        return buf

    @staticmethod
    @transaction.atomic
    def extract_zip_file(
        user,
        zip_record: FileRecord,
        target_folder: Folder | None = None,
        ip_address: str | None = None,
    ) -> list[FileRecord]:
        """Safely extract a stored ZIP file into CloudVault folders/files."""
        FileService.assert_file_access(user, zip_record, required=PERM_DOWNLOAD)
        if target_folder is not None:
            FolderService.assert_folder_access(user, target_folder, required=PERM_EDIT)

        disk_path = storage_engine.resolve_path(zip_record.storage_path)
        if not zipfile.is_zipfile(disk_path):
            raise ValidationError("The selected file is not a valid ZIP archive.")

        extracted_records: list[FileRecord] = []
        folder_cache: dict[str, Folder | None] = {"": target_folder}

        with zipfile.ZipFile(disk_path, "r") as zf:
            infos = zf.infolist()
            if len(infos) > MAX_EXTRACT_FILES:
                raise SecurityViolationError(
                    f"Archive contains too many entries (limit: {MAX_EXTRACT_FILES})."
                )
            total_uncompressed = sum(info.file_size for info in infos)
            if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                raise SecurityViolationError(
                    "Archive uncompressed size exceeds maximum safe extraction limit."
                )

            for info in infos:
                clean_rel = validate_zip_entry_name(info.filename)
                if not clean_rel or info.is_dir():
                    continue
                parts = clean_rel.split("/")
                filename = parts[-1]
                parent_key = ""
                current_parent = target_folder
                for dir_name in parts[:-1]:
                    next_key = f"{parent_key}/{dir_name}" if parent_key else dir_name
                    if next_key not in folder_cache:
                        existing = Folder.objects.filter(
                            owner=user, parent=current_parent, name=dir_name
                        ).first()
                        if existing:
                            folder_cache[next_key] = existing
                        else:
                            folder_cache[next_key] = FolderService.create_folder(
                                owner=user,
                                name=dir_name,
                                parent=current_parent,
                                ip_address=ip_address,
                            )
                    current_parent = folder_cache[next_key]
                    parent_key = next_key

                data = zf.read(info.filename)
                uploaded = SimpleUploadedFile(filename, data)
                created = FileService.upload_file(
                    owner=user,
                    uploaded_file=uploaded,
                    folder=current_parent,
                    ip_address=ip_address,
                )
                extracted_records.append(created)

        return extracted_records
