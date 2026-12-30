"""Management command to purge expired items from the Recycle Bin."""
from __future__ import annotations

from django.core.management.base import BaseCommand

from recyclebin.services import RecycleBinService


class Command(BaseCommand):
    help = "Purge expired recycle bin items according to retention policy."

    def handle(self, *args, **options):
        purged = RecycleBinService.cleanup_expired()
        self.stdout.write(self.style.SUCCESS(f"Purged {purged} expired trash item(s)."))
