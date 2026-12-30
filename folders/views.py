"""Web and DRF API views for folder management."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.exceptions import CloudVaultError
from core.utils import get_client_ip
from folders.forms import FolderCreateForm
from folders.models import Folder, StarredFolder
from folders.serializers import FolderSerializer
from folders.services import FolderService


@login_required
def my_folders_page(request):
    parent_id = request.GET.get("parent")
    current_folder = None
    if parent_id:
        current_folder = get_object_or_404(Folder, id=parent_id, owner=request.user)

    if request.method == "POST":
        form = FolderCreateForm(request.POST)
        if form.is_valid():
            try:
                p_folder = None
                if form.cleaned_data.get("parent_id"):
                    p_folder = Folder.objects.get(
                        id=form.cleaned_data["parent_id"], owner=request.user
                    )
                FolderService.create_folder(
                    owner=request.user,
                    name=form.cleaned_data["name"],
                    parent=p_folder,
                    description=form.cleaned_data.get("description", ""),
                    color=form.cleaned_data.get("color") or "#3b82f6",
                    ip_address=get_client_ip(request),
                )
                messages.success(request, "Folder created.")
                return redirect(request.get_full_path())
            except CloudVaultError as exc:
                messages.error(request, exc.message)

    folders = Folder.objects.filter(owner=request.user, parent=current_folder).order_by("name")
    q = request.GET.get("q", "").strip()
    if q:
        folders = Folder.objects.filter(owner=request.user, name__icontains=q).order_by("name")

    starred_ids = set(
        StarredFolder.objects.filter(user=request.user).values_list("folder_id", flat=True)
    )
    breadcrumbs = current_folder.get_ancestors() + [current_folder] if current_folder else []

    return render(
        request,
        "folders/my_folders.html",
        {
            "folders": folders,
            "current_folder": current_folder,
            "breadcrumbs": breadcrumbs,
            "starred_ids": starred_ids,
            "search_query": q,
            "folder_tree": FolderService.get_folder_tree(request.user),
        },
    )


class FolderViewSet(viewsets.ModelViewSet):
    serializer_class = FolderSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at", "updated_at"]

    def get_queryset(self):
        return Folder.objects.filter(owner=self.request.user)

    def create(self, request, *args, **kwargs):
        name = request.data.get("name", "")
        parent_id = request.data.get("parent")
        parent = None
        if parent_id:
            parent = get_object_or_404(Folder, id=parent_id)
        folder = FolderService.create_folder(
            owner=request.user,
            name=name,
            parent=parent,
            description=request.data.get("description", ""),
            color=request.data.get("color", "#3b82f6"),
            ip_address=get_client_ip(request),
        )
        return Response(FolderSerializer(folder).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def rename(self, request, pk=None):
        folder = self.get_object()
        updated = FolderService.rename_folder(
            request.user, folder, request.data.get("name", ""), ip_address=get_client_ip(request)
        )
        return Response(FolderSerializer(updated).data)

    @action(detail=True, methods=["post"])
    def move(self, request, pk=None):
        folder = self.get_object()
        target_id = request.data.get("target_parent_id")
        target = get_object_or_404(Folder, id=target_id) if target_id else None
        updated = FolderService.move_folder(
            request.user, folder, target, ip_address=get_client_ip(request)
        )
        return Response(FolderSerializer(updated).data)

    @action(detail=True, methods=["post"])
    def copy(self, request, pk=None):
        folder = self.get_object()
        target_id = request.data.get("target_parent_id")
        target = get_object_or_404(Folder, id=target_id) if target_id else None
        copied = FolderService.copy_folder(
            request.user, folder, target, new_name=request.data.get("name")
        )
        return Response(FolderSerializer(copied).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def star(self, request, pk=None):
        folder = self.get_object()
        starred = FolderService.toggle_star(request.user, folder)
        return Response({"starred": starred})

    @action(detail=False, methods=["get"])
    def tree(self, request):
        return Response(FolderService.get_folder_tree(request.user))

    def destroy(self, request, *args, **kwargs):
        folder = self.get_object()
        from recyclebin.services import RecycleBinService

        RecycleBinService.soft_delete_folder(request.user, folder, ip_address=get_client_ip(request))
        return Response(status=status.HTTP_204_NO_CONTENT)
