"""Management command to verify SHA-256 integrity of all stored files."""
from __future__ import annotations

from django.core.management.base import BaseCommand

from files.models import FileRecord
from files.storage_engine import storage_engine
from security.models import FileIntegrityCheck
from security.services import SecurityService


class Command(BaseCommand):
    help = "Verify SHA-256 integrity of all active files in local storage."

    def handle(self, *args, **options):
        total = 0
        passed = 0
        failed = 0
        for rec in FileRecord.objects.all().iterator():
            total += 1
            disk_path = storage_engine.resolve_path(rec.storage_path)
            check = SecurityService.verify_file_integrity(
                file_id=rec.id,
                filename=rec.name,
                expected_sha256=rec.sha256_checksum,
                disk_path=disk_path,
            )
            if check.status == FileIntegrityCheck.STATUS_PASSED:
                passed += 1
            else:
                failed += 1
        self.stdout.write(
            self.style.SUCCESS(f"Verified {total} files: {passed} passed, {failed} failed/missing.")
        )
