"""DRF API views for storage summary, duplicates, large files, and optimization."""
from __future__ import annotations

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from files.serializers import FileRecordSerializer
from storage.models import StorageAlert
from storage.serializers import StorageAlertSerializer
from storage.services import StorageService


class StorageSummaryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(StorageService.get_storage_summary(request.user))


class StorageByCategoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(StorageService.breakdown_by_category(request.user))


class DuplicateFilesAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(StorageService.detect_duplicates(request.user))


class LargeFilesAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        threshold = request.query_params.get("threshold")
        limit = int(threshold) if threshold else None
        files = StorageService.detect_large_files(request.user, threshold_bytes=limit)
        return Response(FileRecordSerializer(files, many=True).data)


class OptimizationReportAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(StorageService.optimization_report(request.user))


class StorageAlertsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        alerts = StorageAlert.objects.filter(user=request.user)[:20]
        return Response(StorageAlertSerializer(alerts, many=True).data)
