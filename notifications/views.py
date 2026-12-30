"""Web and DRF API views for the internal Notification Center."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from notifications.models import Notification
from notifications.serializers import NotificationSerializer
from notifications.services import NotificationService


@login_required
def notifications_page(request):
    if request.method == "POST":
        action_type = request.POST.get("action")
        if action_type == "mark_all_read":
            NotificationService.mark_all_read(request.user)
            messages.success(request, "All notifications marked as read.")
        elif action_type == "mark_read":
            nid = request.POST.get("notification_id")
            if nid:
                NotificationService.mark_as_read(request.user, nid)
        return redirect("notifications_center")

    items = Notification.objects.filter(recipient=request.user)[:50]
    unread_count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return render(
        request,
        "notifications/index.html",
        {"notifications": items, "unread_count": unread_count},
    )


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["notification_type", "is_read"]

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        NotificationService.mark_as_read(request.user, pk)
        return Response({"status": "read"})

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        updated = NotificationService.mark_all_read(request.user)
        return Response({"marked_read": updated})

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        count = Notification.objects.filter(recipient=request.user, is_read=False).count()
        return Response({"unread_count": count})
