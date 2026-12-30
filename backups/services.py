"""Local backup creation, SHA-256 verification, and safe restore services."""
from __future__ import annotations

import json
import sqlite3
import zipfile
from datetime import datetime, timezone as dt_timezone
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from audit.models import AuditLog
from audit.services import AuditService
from backups.models import BackupRecord, BackupSchedule, RestoreRecord
from core.exceptions import IntegrityError, ResourceNotFoundError, ValidationError
from core.utils import compute_sha256_file
from core.validators import ensure_safe_path, validate_zip_entry_name


class BackupService:
    """Service layer for local backup creation, verification, and safe recovery."""

    @staticmethod
    def create_backup(
        *,
        created_by=None,
        name: str = "",
        backup_type: str = BackupRecord.TYPE_FULL,
        ip_address: str | None = None,
    ) -> BackupRecord:
        ts = datetime.now(dt_timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_name = (name or f"cloudvault_{backup_type}_{ts}").strip()
        archive_filename = f"{backup_name}_{ts}.zip".replace(" ", "_")
        backup_root = Path(settings.BACKUPS_STORAGE_ROOT).resolve()
        backup_root.mkdir(parents=True, exist_ok=True)
        archive_path = ensure_safe_path(backup_root, backup_root / archive_filename)

        record = BackupRecord.objects.create(
            name=backup_name,
            backup_type=backup_type,
            status=BackupRecord.STATUS_PENDING,
            archive_path=str(archive_filename),
            created_by=created_by,
        )

        file_count = 0
        try:
            with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                if backup_type in (BackupRecord.TYPE_FULL, BackupRecord.TYPE_DATABASE):
                    db_cfg = settings.DATABASES["default"]
                    if db_cfg["ENGINE"].endswith("sqlite3"):
                        db_path = Path(db_cfg["NAME"])
                        if db_path.exists():
                            tmp_db = backup_root / f"_tmp_db_{record.id}.sqlite3"
                            src_conn = sqlite3.connect(str(db_path))
                            dst_conn = sqlite3.connect(str(tmp_db))
                            src_conn.backup(dst_conn)
                            dst_conn.close()
                            src_conn.close()
                            zf.write(tmp_db, arcname="database/db.sqlite3")
                            tmp_db.unlink(missing_ok=True)
                            file_count += 1

                if backup_type in (BackupRecord.TYPE_FULL, BackupRecord.TYPE_FILES):
                    media_root = Path(settings.MEDIA_STORAGE_ROOT).resolve()
                    if media_root.exists():
                        for p in media_root.rglob("*"):
                            if p.is_file() and "_tmp" not in p.parts:
                                rel = p.relative_to(media_root).as_posix()
                                zf.write(p, arcname=f"media_storage/{rel}")
                                file_count += 1

                manifest = {
                    "backup_id": str(record.id),
                    "name": backup_name,
                    "backup_type": backup_type,
                    "created_at": timezone.now().isoformat(),
                    "file_count": file_count,
                }
                zf.writestr("manifest.json", json.dumps(manifest, indent=2))

            record.size_bytes = archive_path.stat().st_size
            record.sha256_checksum = compute_sha256_file(archive_path)
            record.file_count = file_count
            record.status = BackupRecord.STATUS_COMPLETED
            record.save(
                update_fields=["size_bytes", "sha256_checksum", "file_count", "status", "updated_at"]
            )

            AuditService.log_event(
                category=AuditLog.CATEGORY_BACKUP,
                action="backup.created",
                actor=created_by,
                resource_type="BackupRecord",
                resource_id=str(record.id),
                resource_name=record.name,
                ip_address=ip_address,
                details={"size_bytes": record.size_bytes, "file_count": file_count},
            )
            return record
        except Exception as exc:
            record.status = BackupRecord.STATUS_FAILED
            record.error_message = str(exc)
            record.save(update_fields=["status", "error_message", "updated_at"])
            raise

    @staticmethod
    def verify_backup(backup: BackupRecord, actor=None) -> BackupRecord:
        backup_root = Path(settings.BACKUPS_STORAGE_ROOT).resolve()
        archive_path = ensure_safe_path(backup_root, backup_root / backup.archive_path)
        if not archive_path.exists():
            raise ResourceNotFoundError("Backup archive not found on disk.")

        actual_hash = compute_sha256_file(archive_path)
        if actual_hash != backup.sha256_checksum:
            raise IntegrityError(
                f"Backup checksum mismatch! Expected {backup.sha256_checksum}, got {actual_hash}."
            )
        if not zipfile.is_zipfile(archive_path):
            raise IntegrityError("Backup archive is not a valid ZIP file.")

        with zipfile.ZipFile(archive_path, "r") as zf:
            bad_member = zf.testzip()
            if bad_member is not None:
                raise IntegrityError(f"Corrupted ZIP member detected: {bad_member}")

        backup.status = BackupRecord.STATUS_VERIFIED
        backup.verified_at = timezone.now()
        backup.save(update_fields=["status", "verified_at", "updated_at"])

        AuditService.log_event(
            category=AuditLog.CATEGORY_BACKUP,
            action="backup.verified",
            actor=actor,
            resource_type="BackupRecord",
            resource_id=str(backup.id),
            resource_name=backup.name,
        )
        return backup

    @staticmethod
    def restore_backup_safely(
        backup: BackupRecord,
        *,
        restored_by=None,
        overwrite_missing_only: bool = True,
        ip_address: str | None = None,
    ) -> RestoreRecord:
        """
        Verify and restore backup into a staging directory first, then optionally
        restore missing media files without overwriting active user files.
        """
        BackupService.verify_backup(backup, actor=restored_by)
        backup_root = Path(settings.BACKUPS_STORAGE_ROOT).resolve()
        archive_path = ensure_safe_path(backup_root, backup_root / backup.archive_path)

        staging_dir = ensure_safe_path(
            backup_root,
            backup_root / "restores" / f"restore_{backup.id}_{int(timezone.now().timestamp())}",
        )
        staging_dir.mkdir(parents=True, exist_ok=True)

        files_restored = 0
        skipped_existing = 0
        media_root = Path(settings.MEDIA_STORAGE_ROOT).resolve()

        with zipfile.ZipFile(archive_path, "r") as zf:
            for info in zf.infolist():
                clean_entry = validate_zip_entry_name(info.filename)
                if not clean_entry or info.is_dir():
                    continue
                target_stage = ensure_safe_path(staging_dir, staging_dir / clean_entry)
                target_stage.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, open(target_stage, "wb") as dst:
                    dst.write(src.read())

                if clean_entry.startswith("media_storage/"):
                    rel_media = clean_entry[len("media_storage/") :]
                    live_target = ensure_safe_path(media_root, media_root / rel_media)
                    if overwrite_missing_only and live_target.exists():
                        skipped_existing += 1
                    else:
                        live_target.parent.mkdir(parents=True, exist_ok=True)
                        live_target.write_bytes(target_stage.read_bytes())
                        files_restored += 1

        restore_rec = RestoreRecord.objects.create(
            backup=backup,
            restored_by=restored_by,
            staging_path=str(staging_dir),
            files_restored=files_restored,
            db_restored=False,
            status="completed",
            report={
                "staging_dir": str(staging_dir),
                "files_restored_to_live": files_restored,
                "skipped_existing_active_files": skipped_existing,
                "overwrite_missing_only": overwrite_missing_only,
            },
        )
        AuditService.log_event(
            category=AuditLog.CATEGORY_BACKUP,
            action="backup.restored",
            actor=restored_by,
            resource_type="RestoreRecord",
            resource_id=str(restore_rec.id),
            resource_name=backup.name,
            ip_address=ip_address,
            details=restore_rec.report,
        )
        return restore_rec

    @staticmethod
    def run_scheduled_backups() -> list[BackupRecord]:
        created = []
        for sched in BackupSchedule.objects.filter(is_enabled=True):
            rec = BackupService.create_backup(name=sched.name, backup_type=sched.backup_type)
            sched.last_run_at = timezone.now()
            sched.save(update_fields=["last_run_at", "updated_at"])
            created.append(rec)
        return created
