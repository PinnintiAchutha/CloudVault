"""Local Celery background tasks for CloudVault maintenance and indexing."""
from __future__ import annotations

import logging

from celery import shared_task

logger = logging.getLogger("cloudvault")


@shared_task
def async_index_file(file_id: str) -> bool:
    """Index a single FileRecord in the local search index."""
    from files.models import FileRecord
    from search.indexer import SearchIndexer

    rec = FileRecord.objects.filter(id=file_id).first()
    if not rec:
        return False
    SearchIndexer.index_file(rec)
    return True


@shared_task
def scheduled_recyclebin_cleanup() -> int:
    """Purge expired trash items according to active TrashRetentionPolicy."""
    from recyclebin.services import RecycleBinService

    purged = RecycleBinService.cleanup_expired()
    logger.info("Scheduled recycle bin cleanup purged %d items.", purged)
    return purged


@shared_task
def scheduled_backup_run() -> int:
    """Execute all enabled local BackupSchedule jobs."""
    from backups.services import BackupService

    created = BackupService.run_scheduled_backups()
    logger.info("Scheduled backup run created %d backup(s).", len(created))
    return len(created)


@shared_task
def scheduled_integrity_audit() -> dict:
    """Verify SHA-256 checksums for all active files on local storage."""
    from files.models import FileRecord
    from files.storage_engine import storage_engine
    from security.models import FileIntegrityCheck
    from security.services import SecurityService

    passed = 0
    failed = 0
    for rec in FileRecord.objects.all().iterator():
        check = SecurityService.verify_file_integrity(
            file_id=rec.id,
            filename=rec.name,
            expected_sha256=rec.sha256_checksum,
            disk_path=storage_engine.resolve_path(rec.storage_path),
        )
        if check.status == FileIntegrityCheck.STATUS_PASSED:
            passed += 1
        else:
            failed += 1
    return {"passed": passed, "failed": failed}
