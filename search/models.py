"""Search models: SearchIndex and SearchHistory."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from core.models import TimeStampedModel
from files.models import FileRecord


class SearchIndex(TimeStampedModel):
    """Local full-text search index storing extracted document text."""

    file = models.OneToOneField(
        FileRecord,
        on_delete=models.CASCADE,
        related_name="search_index",
    )
    filename_tokens = models.CharField(max_length=512, db_index=True)
    extracted_text = models.TextField(blank=True)
    indexed_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cv_search_index"

    def __str__(self) -> str:
        return f"SearchIndex({self.file.name})"


class SearchHistory(TimeStampedModel):
    """Records user search queries and applied filters."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="search_history",
    )
    query = models.CharField(max_length=255, blank=True)
    filters = models.JSONField(default=dict, blank=True)
    result_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "cv_search_history"
        ordering = ["-created_at"]
        verbose_name_plural = "Search history"

    def __str__(self) -> str:
        return f"{self.user.username}: '{self.query}' ({self.result_count})"
