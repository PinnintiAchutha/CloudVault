"""Web and DRF API views for audit logs and compliance reports."""
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import render
from rest_framework import viewsets
from rest_framework.decorators import action

from audit.models import AuditLog, DownloadHistory, LoginHistory, UploadHistory
from audit.reports import export_audit_logs_csv, export_audit_logs_json
from audit.serializers import (
    AuditLogSerializer,
    DownloadHistorySerializer,
    LoginHistorySerializer,
    UploadHistorySerializer,
)
from authentication.permissions import role_required
from core.constants import ROLE_ADMIN, ROLE_AUDITOR
from core.pagination import LargeResultsSetPagination
from core.permissions import IsAdminOrAuditor


@login_required
@role_required(ROLE_ADMIN, ROLE_AUDITOR)
def audit_logs_page(request):
    qs = AuditLog.objects.all()
    category = request.GET.get("category", "").strip()
    search = request.GET.get("q", "").strip()
    if category:
        qs = qs.filter(category=category)
    if search:
        qs = qs.filter(action__icontains=search) | qs.filter(actor_username__icontains=search) | qs.filter(resource_name__icontains=search)

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    return render(
        request,
        "audit/logs.html",
        {
            "page_obj": page_obj,
            "categories": AuditLog.CATEGORY_CHOICES,
            "selected_category": category,
            "search_query": search,
        },
    )


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminOrAuditor]
    pagination_class = LargeResultsSetPagination
    filterset_fields = ["category", "action", "status", "actor_username"]
    search_fields = ["action", "actor_username", "resource_name"]

    @action(detail=False, methods=["get"])
    def export_csv(self, request):
        qs = self.filter_queryset(self.get_queryset())[:5000]
        csv_data = export_audit_logs_csv(qs)
        resp = HttpResponse(csv_data, content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="cloudvault_audit_logs.csv"'
        return resp

    @action(detail=False, methods=["get"])
    def export_json(self, request):
        qs = self.filter_queryset(self.get_queryset())[:5000]
        json_data = export_audit_logs_json(qs)
        resp = HttpResponse(json_data, content_type="application/json")
        resp["Content-Disposition"] = 'attachment; filename="cloudvault_audit_logs.json"'
        return resp


class DownloadHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DownloadHistory.objects.select_related("user").all()
    serializer_class = DownloadHistorySerializer
    permission_classes = [IsAdminOrAuditor]


class UploadHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UploadHistory.objects.select_related("user").all()
    serializer_class = UploadHistorySerializer
    permission_classes = [IsAdminOrAuditor]


class LoginHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LoginHistory.objects.all()
    serializer_class = LoginHistorySerializer
    permission_classes = [IsAdminOrAuditor]
