"""Advanced search service supporting metadata, filters, FTS, recent, and frequent files."""
from __future__ import annotations

from django.db import connection
from django.db.models import Q

from files.models import FileRecord
from search.models import SearchHistory


class SearchService:
    """Service layer for local multi-criteria and full-text file search."""

    @staticmethod
    def search_files(
        user,
        *,
        query: str = "",
        extension: str = "",
        category: str = "",
        min_size: int | None = None,
        max_size: int | None = None,
        date_from=None,
        date_to=None,
        owner_username: str = "",
        folder_id=None,
        tag: str = "",
        author: str = "",
        record_history: bool = True,
    ):
        qs = FileRecord.objects.select_related("owner", "folder", "extracted_metadata").prefetch_related("tags")
        if not (user.is_superuser or getattr(user, "role", None) == "admin"):
            qs = qs.filter(Q(owner=user) | Q(permissions__user=user)).distinct()

        q_text = (query or "").strip()
        if q_text:
            fts_ids = SearchService._fts_match_ids(q_text)
            text_q = (
                Q(name__icontains=q_text)
                | Q(description__icontains=q_text)
                | Q(search_index__extracted_text__icontains=q_text)
                | Q(tags__name__icontains=q_text)
            )
            if fts_ids:
                text_q |= Q(id__in=fts_ids)
            qs = qs.filter(text_q).distinct()

        if extension:
            ext = extension if extension.startswith(".") else f".{extension}"
            qs = qs.filter(extension__iexact=ext)
        if category:
            qs = qs.filter(category__iexact=category)
        if min_size is not None:
            qs = qs.filter(file_size__gte=min_size)
        if max_size is not None:
            qs = qs.filter(file_size__lte=max_size)
        if date_from:
            qs = qs.filter(created_at__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__lte=date_to)
        if owner_username:
            qs = qs.filter(owner__username__icontains=owner_username.strip())
        if folder_id:
            qs = qs.filter(folder_id=folder_id)
        if tag:
            qs = qs.filter(tags__name__iexact=tag.strip())
        if author:
            qs = qs.filter(extracted_metadata__author__icontains=author.strip())

        results = qs.order_by("-updated_at")
        if record_history and (q_text or extension or category or tag):
            SearchHistory.objects.create(
                user=user,
                query=q_text[:255],
                filters={
                    "extension": extension,
                    "category": category,
                    "min_size": min_size,
                    "max_size": max_size,
                    "tag": tag,
                },
                result_count=results.count(),
            )
        return results

    @staticmethod
    def _fts_match_ids(query_text: str) -> list[str]:
        if connection.vendor != "sqlite":
            return []
        try:
            safe_term = query_text.replace('"', '""')
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT file_id FROM cv_files_fts WHERE cv_files_fts MATCH ? LIMIT 200",
                    [f'"{safe_term}"*'],
                )
                return [row[0] for row in cursor.fetchall()]
        except Exception:
            return []

    @staticmethod
    def recent_files(user, limit: int = 20):
        return FileRecord.objects.filter(owner=user).order_by("-last_accessed_at", "-created_at")[:limit]

    @staticmethod
    def frequent_files(user, limit: int = 20):
        return FileRecord.objects.filter(owner=user, access_count__gt=0).order_by("-access_count")[:limit]
