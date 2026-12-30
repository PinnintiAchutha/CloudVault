"""Management command to execute scheduled local backups."""
from __future__ import annotations

from django.core.management.base import BaseCommand

from backups.services import BackupService


class Command(BaseCommand):
    help = "Run enabled local backup schedules."

    def handle(self, *args, **options):
        created = BackupService.run_scheduled_backups()
        self.stdout.write(self.style.SUCCESS(f"Completed {len(created)} scheduled backup(s)."))
