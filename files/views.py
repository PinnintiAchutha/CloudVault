"""Web and DRF API views for file upload, download, operations, and bulk ZIPs."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.constants import PERM_MANAGE
from core.exceptions import CloudVaultError
from core.utils import get_client_ip
from files.archives import ArchiveService
from files.models import Favorite, FileRecord
from files.operations import FileOperationsService
from files.serializers import FileRecordSerializer, FileTagSerializer
from files.services import FileService
from folders.models import Folder

User = get_user_model()


@login_required
def my_files_page(request):
    folder_id = request.GET.get("folder")
    current_folder = None
    if folder_id:
        current_folder = get_object_or_404(Folder, id=folder_id, owner=request.user)

    if request.method == "POST" and request.FILES.getlist("files"):
        uploaded = request.FILES.getlist("files")
        try:
            FileService.upload_multiple(
                owner=request.user,
                uploaded_files=uploaded,
                folder=current_folder,
                ip_address=get_client_ip(request),
            )
            messages.success(request, f"Uploaded {len(uploaded)} file(s) successfully.")
        except CloudVaultError as exc:
            messages.error(request, exc.message)
        return redirect(request.get_full_path())

    qs = FileRecord.objects.filter(owner=request.user, folder=current_folder)
    category = request.GET.get("category", "").strip()
    sort = request.GET.get("sort", "-updated_at")
    if category:
        qs = qs.filter(category=category)
    if sort in ("name", "-name", "file_size", "-file_size", "created_at", "-created_at", "updated_at", "-updated_at"):
        qs = qs.order_by(sort)

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    fav_ids = set(Favorite.objects.filter(user=request.user).values_list("file_id", flat=True))
    subfolders = Folder.objects.filter(owner=request.user, parent=current_folder).order_by("name")
    all_folders = Folder.objects.filter(owner=request.user).order_by("name")

    return render(
        request,
        "files/my_files.html",
        {
            "page_obj": page_obj,
            "current_folder": current_folder,
            "subfolders": subfolders,
            "all_folders": all_folders,
            "fav_ids": fav_ids,
            "selected_category": category,
            "selected_sort": sort,
        },
    )


@login_required
def recent_files_page(request):
    files = FileRecord.objects.filter(owner=request.user).order_by("-last_accessed_at", "-updated_at")[:50]
    return render(request, "files/recent.html", {"files": files})


@login_required
def favorites_page(request):
    favs = Favorite.objects.select_related("file").filter(user=request.user, file__is_deleted=False)
    return render(request, "files/favorites.html", {"favorites": favs})


class FileViewSet(viewsets.ModelViewSet):
    serializer_class = FileRecordSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ["category", "extension", "folder"]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "file_size", "created_at", "updated_at", "access_count"]

    def get_queryset(self):
        return FileRecord.objects.filter(owner=self.request.user).select_related("extracted_metadata").prefetch_related("tags")

    def create(self, request, *args, **kwargs):
        uploaded_files = request.FILES.getlist("files") or request.FILES.getlist("file")
        if not uploaded_files:
            return Response({"detail": "No file provided."}, status=status.HTTP_400_BAD_REQUEST)

        folder_id = request.data.get("folder")
        folder = get_object_or_404(Folder, id=folder_id) if folder_id else None
        description = request.data.get("description", "")

        if len(uploaded_files) == 1:
            record = FileService.upload_file(
                owner=request.user,
                uploaded_file=uploaded_files[0],
                folder=folder,
                description=description,
                ip_address=get_client_ip(request),
            )
            return Response(FileRecordSerializer(record).data, status=status.HTTP_201_CREATED)

        records = FileService.upload_multiple(
            owner=request.user,
            uploaded_files=uploaded_files,
            folder=folder,
            ip_address=get_client_ip(request),
        )
        return Response(FileRecordSerializer(records, many=True).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        file_record = get_object_or_404(FileRecord, id=pk)
        disk_path, record = FileService.prepare_download(
            request.user, file_record, ip_address=get_client_ip(request)
        )
        return FileResponse(
            open(disk_path, "rb"),
            as_attachment=True,
            filename=record.name,
            content_type=record.mime_type,
        )

    @action(detail=True, methods=["post"])
    def rename(self, request, pk=None):
        file_record = get_object_or_404(FileRecord, id=pk)
        updated = FileOperationsService.rename_file(
            request.user, file_record, request.data.get("name", ""), ip_address=get_client_ip(request)
        )
        return Response(FileRecordSerializer(updated).data)

    @action(detail=True, methods=["post"])
    def move(self, request, pk=None):
        file_record = get_object_or_404(FileRecord, id=pk)
        target_id = request.data.get("folder_id")
        target = get_object_or_404(Folder, id=target_id) if target_id else None
        updated = FileOperationsService.move_file(
            request.user, file_record, target, ip_address=get_client_ip(request)
        )
        return Response(FileRecordSerializer(updated).data)

    @action(detail=True, methods=["post"])
    def copy(self, request, pk=None):
        file_record = get_object_or_404(FileRecord, id=pk)
        target_id = request.data.get("folder_id")
        target = get_object_or_404(Folder, id=target_id) if target_id else None
        copied = FileOperationsService.copy_file(
            request.user, file_record, target, new_name=request.data.get("name")
        )
        return Response(FileRecordSerializer(copied).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def favorite(self, request, pk=None):
        file_record = get_object_or_404(FileRecord, id=pk)
        is_fav = FileOperationsService.toggle_favorite(request.user, file_record)
        return Response({"favorited": is_fav})

    @action(detail=True, methods=["post"])
    def tags(self, request, pk=None):
        file_record = get_object_or_404(FileRecord, id=pk)
        tag = FileOperationsService.add_tag(
            request.user,
            file_record,
            request.data.get("name", ""),
            color=request.data.get("color", "#6366f1"),
        )
        return Response(FileTagSerializer(tag).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def transfer_ownership(self, request, pk=None):
        file_record = get_object_or_404(FileRecord, id=pk)
        new_owner = get_object_or_404(User, username=request.data.get("username", ""))
        updated = FileOperationsService.transfer_ownership(
            request.user, file_record, new_owner, ip_address=get_client_ip(request)
        )
        return Response(FileRecordSerializer(updated).data)

    @action(detail=True, methods=["post"])
    def extract_zip(self, request, pk=None):
        zip_record = get_object_or_404(FileRecord, id=pk)
        target_id = request.data.get("folder_id")
        target = get_object_or_404(Folder, id=target_id) if target_id else None
        extracted = ArchiveService.extract_zip_file(
            request.user, zip_record, target_folder=target, ip_address=get_client_ip(request)
        )
        return Response(
            {"extracted_count": len(extracted), "files": FileRecordSerializer(extracted, many=True).data},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["post"])
    def bulk_download(self, request):
        file_ids = request.data.get("file_ids", [])
        buf = ArchiveService.create_zip_buffer(request.user, file_ids)
        resp = HttpResponse(buf.getvalue(), content_type="application/zip")
        resp["Content-Disposition"] = 'attachment; filename="cloudvault_bundle.zip"'
        return resp

    @action(detail=False, methods=["post"])
    def bulk_delete(self, request):
        from recyclebin.services import RecycleBinService

        file_ids = request.data.get("file_ids", [])
        count = RecycleBinService.bulk_soft_delete_files(
            request.user, file_ids, ip_address=get_client_ip(request)
        )
        return Response({"deleted_count": count})

    def destroy(self, request, *args, **kwargs):
        file_record = get_object_or_404(FileRecord, id=kwargs.get("pk"))
        FileService.assert_file_access(request.user, file_record, required=PERM_MANAGE)
        from recyclebin.services import RecycleBinService

        RecycleBinService.soft_delete_file(
            request.user, file_record, ip_address=get_client_ip(request)
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
