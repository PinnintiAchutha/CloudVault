"""DRF serializers for search results and search history."""
from __future__ import annotations

from rest_framework import serializers

from search.models import SearchHistory


class SearchHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SearchHistory
        fields = ["id", "query", "filters", "result_count", "created_at"]
