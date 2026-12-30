"""Admin registration for search models."""
from django.contrib import admin

from search.models import SearchHistory, SearchIndex


@admin.register(SearchIndex)
class SearchIndexAdmin(admin.ModelAdmin):
    list_display = ("file", "filename_tokens", "indexed_at")
    search_fields = ("filename_tokens",)


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    list_display = ("user", "query", "result_count", "created_at")
    search_fields = ("user__username", "query")
