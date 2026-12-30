"""Web and API views for storage analytics."""
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from analytics.services import AnalyticsService
from storage.services import StorageService


@login_required
def storage_analytics_page(request):
    payload = AnalyticsService.full_analytics_payload(request.user)
    large_files = StorageService.detect_large_files(request.user)
    duplicates = StorageService.detect_duplicates(request.user)
    return render(
        request,
        "analytics/storage.html",
        {
            "analytics": payload,
            "large_files": large_files,
            "duplicates": duplicates,
        },
    )


class AnalyticsOverviewAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(AnalyticsService.full_analytics_payload(request.user))
