"""Web and DRF API views for the Recycle Bin."""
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
from recyclebin.models import TrashItem
from recyclebin.serializers import TrashItemSerializer
from recyclebin.services import RecycleBinService


@login_required
def recycle_bin_page(request):
    if request.method == "POST":
        action_type = request.POST.get("action")
        item_id = request.POST.get("trash_id")
        try:
            if action_type == "restore" and item_id:
                item = get_object_or_404(TrashItem, id=item_id, owner=request.user)
                RecycleBinService.restore_item(request.user, item, ip_address=get_client_ip(request))
                messages.success(request, f"Restored '{item.item_name}'.")
            elif action_type == "permanent_delete" and item_id:
                item = get_object_or_404(TrashItem, id=item_id, owner=request.user)
                RecycleBinService.permanent_delete(
                    request.user, item, confirmed=True, ip_address=get_client_ip(request)
                )
                messages.info(request, f"Permanently deleted '{item.item_name}'.")
            elif action_type == "bulk_restore":
                ids = request.POST.getlist("trash_ids")
                count = RecycleBinService.bulk_restore(request.user, ids, ip_address=get_client_ip(request))
                messages.success(request, f"Restored {count} item(s).")
        except CloudVaultError as exc:
            messages.error(request, exc.message)
        return redirect("recycle_bin")

    active_trash = TrashItem.objects.filter(
        owner=request.user, restored_at__isnull=True, permanently_deleted_at__isnull=True
    )
    history = TrashItem.objects.filter(owner=request.user).exclude(
        restored_at__isnull=True, permanently_deleted_at__isnull=True
    )[:30]
    return render(
        request,
        "recyclebin/index.html",
        {"trash_items": active_trash, "trash_history": history},
    )


class TrashItemViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TrashItemSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return TrashItem.objects.filter(
            owner=self.request.user,
            restored_at__isnull=True,
            permanently_deleted_at__isnull=True,
        )

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        item = self.get_object()
        RecycleBinService.restore_item(request.user, item, ip_address=get_client_ip(request))
        return Response(TrashItemSerializer(item).data)

    @action(detail=False, methods=["post"])
    def bulk_restore(self, request):
        ids = request.data.get("trash_ids", [])
        count = RecycleBinService.bulk_restore(
            request.user, ids, ip_address=get_client_ip(request)
        )
        return Response({"restored_count": count})

    @action(detail=True, methods=["delete", "post"])
    def permanent_delete(self, request, pk=None):
        item = self.get_object()
        confirmed = bool(request.data.get("confirmed", False))
        RecycleBinService.permanent_delete(
            request.user, item, confirmed=confirmed, ip_address=get_client_ip(request)
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
