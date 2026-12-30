"""Management command to rebuild the local full-text search index."""
from __future__ import annotations

from django.core.management.base import BaseCommand

from search.indexer import SearchIndexer


class Command(BaseCommand):
    help = "Rebuild the local full-text search index for all active files."

    def handle(self, *args, **options):
        count = SearchIndexer.rebuild_all_indexes()
        self.stdout.write(self.style.SUCCESS(f"Indexed {count} file(s)."))
