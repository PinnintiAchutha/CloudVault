"""Web and DRF API views for advanced search."""
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from files.serializers import FileRecordSerializer
from search.models import SearchHistory
from search.serializers import SearchHistorySerializer
from search.services import SearchService


@login_required
def search_results_page(request):
    q = request.GET.get("q", "").strip()
    ext = request.GET.get("extension", "").strip()
    cat = request.GET.get("category", "").strip()
    tag = request.GET.get("tag", "").strip()
    min_size_raw = request.GET.get("min_size", "").strip()
    max_size_raw = request.GET.get("max_size", "").strip()

    min_size = int(min_size_raw) if min_size_raw.isdigit() else None
    max_size = int(max_size_raw) if max_size_raw.isdigit() else None

    results = SearchService.search_files(
        request.user,
        query=q,
        extension=ext,
        category=cat,
        min_size=min_size,
        max_size=max_size,
        tag=tag,
    )
    paginator = Paginator(results, 25)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    history = SearchHistory.objects.filter(user=request.user)[:10]

    return render(
        request,
        "search/results.html",
        {
            "page_obj": page_obj,
            "query": q,
            "extension": ext,
            "category": cat,
            "tag": tag,
            "history": history,
        },
    )


class SearchAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        p = request.query_params
        min_size = int(p["min_size"]) if p.get("min_size", "").isdigit() else None
        max_size = int(p["max_size"]) if p.get("max_size", "").isdigit() else None
        qs = SearchService.search_files(
            request.user,
            query=p.get("q", ""),
            extension=p.get("extension", ""),
            category=p.get("category", ""),
            min_size=min_size,
            max_size=max_size,
            owner_username=p.get("owner", ""),
            folder_id=p.get("folder"),
            tag=p.get("tag", ""),
            author=p.get("author", ""),
        )
        return Response(FileRecordSerializer(qs[:100], many=True).data)


class SearchHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = SearchHistory.objects.filter(user=request.user)[:25]
        return Response(SearchHistorySerializer(qs, many=True).data)


class FrequentFilesAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        files = SearchService.frequent_files(request.user)
        return Response(FileRecordSerializer(files, many=True).data)
