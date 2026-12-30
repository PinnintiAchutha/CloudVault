"""Web and DRF API views for file and folder sharing."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.exceptions import CloudVaultError
from core.utils import get_client_ip
from files.models import FileRecord
from files.services import FileService
from folders.models import Folder
from sharing.models import FileShare, FolderShare
from sharing.serializers import FileShareSerializer, FolderShareSerializer
from sharing.services import SharingService

User = get_user_model()


@login_required
def shared_files_page(request):
    if request.method == "POST":
        action_type = request.POST.get("action")
        if action_type == "create_share":
            try:
                file_obj = get_object_or_404(FileRecord, id=request.POST.get("file_id"))
                username = request.POST.get("username", "").strip()
                recipient = User.objects.filter(username=username).first() if username else None
                expires_hours = request.POST.get("expires_hours")
                SharingService.share_file(
                    shared_by=request.user,
                    file_record=file_obj,
                    shared_with=recipient,
                    permission=request.POST.get("permission", "read"),
                    is_link_share=bool(request.POST.get("is_link_share")),
                    requires_authentication=not bool(request.POST.get("allow_token_only")),
                    expires_in_hours=int(expires_hours) if expires_hours else 72,
                    ip_address=get_client_ip(request),
                )
                messages.success(request, "File shared successfully.")
            except CloudVaultError as exc:
                messages.error(request, exc.message)
        elif action_type == "revoke":
            share = get_object_or_404(FileShare, id=request.POST.get("share_id"))
            SharingService.revoke_file_share(request.user, share, ip_address=get_client_ip(request))
            messages.info(request, "Share revoked.")
        return redirect("shared_files")

    shared_with_me = FileShare.objects.select_related("file", "shared_by").filter(
        shared_with=request.user, is_revoked=False
    )
    shared_by_me = FileShare.objects.select_related("file", "shared_with").filter(
        shared_by=request.user
    )
    my_files = FileRecord.objects.filter(owner=request.user)[:100]
    return render(
        request,
        "sharing/shared_files.html",
        {
            "shared_with_me": shared_with_me,
            "shared_by_me": shared_by_me,
            "my_files": my_files,
        },
    )


@login_required
def shared_folders_page(request):
    if request.method == "POST":
        action_type = request.POST.get("action")
        if action_type == "create_folder_share":
            try:
                folder = get_object_or_404(Folder, id=request.POST.get("folder_id"))
                username = request.POST.get("username", "").strip()
                recipient = get_object_or_404(User, username=username)
                SharingService.share_folder(
                    shared_by=request.user,
                    folder=folder,
                    shared_with=recipient,
                    permission=request.POST.get("permission", "read"),
                    ip_address=get_client_ip(request),
                )
                messages.success(request, "Folder shared.")
            except CloudVaultError as exc:
                messages.error(request, exc.message)
        elif action_type == "revoke":
            share = get_object_or_404(FolderShare, id=request.POST.get("share_id"))
            SharingService.revoke_folder_share(request.user, share, ip_address=get_client_ip(request))
            messages.info(request, "Folder share revoked.")
        return redirect("shared_folders")

    shared_with_me = FolderShare.objects.select_related("folder", "shared_by").filter(
        shared_with=request.user, is_revoked=False
    )
    shared_by_me = FolderShare.objects.select_related("folder", "shared_with").filter(
        shared_by=request.user
    )
    my_folders = Folder.objects.filter(owner=request.user)[:100]
    return render(
        request,
        "sharing/shared_folders.html",
        {
            "shared_with_me": shared_with_me,
            "shared_by_me": shared_by_me,
            "my_folders": my_folders,
        },
    )


def share_link_page(request, token: str):
    error_message = None
    share = None
    try:
        share = SharingService.validate_file_share_access(
            token,
            user=request.user,
            link_password=request.GET.get("password", ""),
            require_download=False,
            ip_address=get_client_ip(request),
        )
    except CloudVaultError as exc:
        error_message = exc.message
    return render(
        request,
        "sharing/share_link.html",
        {"share": share, "error_message": error_message, "token": token},
    )


class FileShareViewSet(viewsets.ModelViewSet):
    serializer_class = FileShareSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return FileShare.objects.filter(shared_by=self.request.user) | FileShare.objects.filter(
            shared_with=self.request.user
        )

    def create(self, request, *args, **kwargs):
        file_record = get_object_or_404(FileRecord, id=request.data.get("file"))
        recipient_id = request.data.get("shared_with")
        recipient = get_object_or_404(User, id=recipient_id) if recipient_id else None
        share = SharingService.share_file(
            shared_by=request.user,
            file_record=file_record,
            shared_with=recipient,
            permission=request.data.get("permission", "read"),
            is_link_share=bool(request.data.get("is_link_share", False)),
            requires_authentication=bool(request.data.get("requires_authentication", True)),
            link_password=request.data.get("password", ""),
            expires_in_hours=request.data.get("expires_in_hours", 72),
            max_downloads=request.data.get("max_downloads"),
            ip_address=get_client_ip(request),
        )
        return Response(FileShareSerializer(share).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        share = get_object_or_404(FileShare, id=pk)
        updated = SharingService.revoke_file_share(
            request.user, share, ip_address=get_client_ip(request)
        )
        return Response(FileShareSerializer(updated).data)


class FolderShareViewSet(viewsets.ModelViewSet):
    serializer_class = FolderShareSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return FolderShare.objects.filter(shared_by=self.request.user) | FolderShare.objects.filter(
            shared_with=self.request.user
        )

    def create(self, request, *args, **kwargs):
        folder = get_object_or_404(Folder, id=request.data.get("folder"))
        recipient_id = request.data.get("shared_with")
        recipient = get_object_or_404(User, id=recipient_id) if recipient_id else None
        share = SharingService.share_folder(
            shared_by=request.user,
            folder=folder,
            shared_with=recipient,
            permission=request.data.get("permission", "read"),
            expires_in_hours=request.data.get("expires_in_hours", 72),
            ip_address=get_client_ip(request),
        )
        return Response(FolderShareSerializer(share).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        share = get_object_or_404(FolderShare, id=pk)
        updated = SharingService.revoke_folder_share(
            request.user, share, ip_address=get_client_ip(request)
        )
        return Response(FolderShareSerializer(updated).data)


class ShareTokenDownloadAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, token: str):
        share = SharingService.validate_file_share_access(
            token,
            user=request.user,
            link_password=request.query_params.get("password", ""),
            require_download=True,
            ip_address=get_client_ip(request),
        )
        disk_path, record = FileService.prepare_download(
            request.user,
            share.file,
            ip_address=get_client_ip(request),
            via_share_link=True,
        )
        return FileResponse(
            open(disk_path, "rb"),
            as_attachment=True,
            filename=record.name,
            content_type=record.mime_type,
        )
