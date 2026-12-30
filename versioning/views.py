"""Web and DRF API views for file version history."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.constants import PERM_READ
from core.exceptions import CloudVaultError
from core.utils import get_client_ip
from files.models import FileRecord
from files.services import FileService
from versioning.models import FileVersion
from versioning.serializers import FileVersionSerializer
from versioning.services import VersionService


@login_required
def version_history_page(request, file_id):
    file_record = get_object_or_404(FileRecord, id=file_id)
    FileService.assert_file_access(request.user, file_record, required=PERM_READ)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "upload_version" and request.FILES.get("file"):
            try:
                VersionService.upload_new_version(
                    user=request.user,
                    file_record=file_record,
                    uploaded_file=request.FILES["file"],
                    comment=request.POST.get("comment", ""),
                    ip_address=get_client_ip(request),
                )
                messages.success(request, "New version uploaded.")
            except CloudVaultError as exc:
                messages.error(request, exc.message)
            return redirect("file_version_history", file_id=file_record.id)
        elif action == "restore_version":
            try:
                v_num = int(request.POST.get("version_number", 0))
                VersionService.restore_version(
                    request.user, file_record, v_num, ip_address=get_client_ip(request)
                )
                messages.success(request, f"Restored version {v_num}.")
            except (CloudVaultError, ValueError) as exc:
                messages.error(request, getattr(exc, "message", str(exc)))
            return redirect("file_version_history", file_id=file_record.id)

    versions = FileVersion.objects.filter(file=file_record).select_related("uploaded_by")
    return render(
        request,
        "versioning/history.html",
        {"file": file_record, "versions": versions},
    )


class FileVersionListUploadAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request, file_id):
        file_record = get_object_or_404(FileRecord, id=file_id)
        FileService.assert_file_access(request.user, file_record, required=PERM_READ)
        versions = FileVersion.objects.filter(file=file_record).select_related("uploaded_by")
        return Response(FileVersionSerializer(versions, many=True).data)

    def post(self, request, file_id):
        file_record = get_object_or_404(FileRecord, id=file_id)
        uploaded = request.FILES.get("file")
        if not uploaded:
            return Response({"detail": "No file provided."}, status=status.HTTP_400_BAD_REQUEST)
        version = VersionService.upload_new_version(
            user=request.user,
            file_record=file_record,
            uploaded_file=uploaded,
            comment=request.data.get("comment", ""),
            ip_address=get_client_ip(request),
        )
        return Response(FileVersionSerializer(version).data, status=status.HTTP_201_CREATED)


class FileVersionRestoreAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, file_id, version_number: int):
        file_record = get_object_or_404(FileRecord, id=file_id)
        restored = VersionService.restore_version(
            request.user, file_record, version_number, ip_address=get_client_ip(request)
        )
        return Response(FileVersionSerializer(restored).data, status=status.HTTP_201_CREATED)


class FileVersionDownloadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, file_id, version_number: int):
        file_record = get_object_or_404(FileRecord, id=file_id)
        disk_path, version = VersionService.prepare_version_download(
            request.user, file_record, version_number
        )
        return FileResponse(
            open(disk_path, "rb"),
            as_attachment=True,
            filename=f"v{version.version_number}_{file_record.name}",
            content_type=file_record.mime_type,
        )


class FileVersionCompareAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, file_id):
        file_record = get_object_or_404(FileRecord, id=file_id)
        v1 = int(request.query_params.get("v1", 1))
        v2 = int(request.query_params.get("v2", file_record.current_version_number))
        return Response(VersionService.compare_versions(request.user, file_record, v1, v2))
