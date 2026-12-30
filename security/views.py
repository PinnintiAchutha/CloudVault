"""DRF API views for security policies, alerts, IP blocklist, and integrity checks."""
from __future__ import annotations

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.permissions import IsAdminOrAuditor, IsAdminUserRole
from security.models import (
    FileIntegrityCheck,
    IPBlocklist,
    SecurityPolicy,
    SuspiciousActivityAlert,
)
from security.serializers import (
    FileIntegrityCheckSerializer,
    IPBlocklistSerializer,
    SecurityPolicySerializer,
    SuspiciousActivityAlertSerializer,
)
from security.services import SecurityService


class SecurityPolicyViewSet(viewsets.ModelViewSet):
    queryset = SecurityPolicy.objects.all().order_by("-created_at")
    serializer_class = SecurityPolicySerializer
    permission_classes = [IsAdminUserRole]


class IPBlocklistViewSet(viewsets.ModelViewSet):
    queryset = IPBlocklist.objects.all().order_by("-created_at")
    serializer_class = IPBlocklistSerializer
    permission_classes = [IsAdminUserRole]

    def perform_create(self, serializer):
        serializer.save(blocked_by=self.request.user)


class SuspiciousActivityAlertViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SuspiciousActivityAlert.objects.select_related("user").all()
    serializer_class = SuspiciousActivityAlertSerializer
    permission_classes = [IsAdminOrAuditor]
    filterset_fields = ["severity", "is_resolved", "event_type"]

    @action(detail=True, methods=["post"], permission_classes=[IsAdminUserRole])
    def resolve(self, request, pk=None):
        alert = self.get_object()
        SecurityService.resolve_alert(alert, request.user)
        return Response(SuspiciousActivityAlertSerializer(alert).data)


class FileIntegrityCheckViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = FileIntegrityCheck.objects.all()
    serializer_class = FileIntegrityCheckSerializer
    permission_classes = [IsAdminOrAuditor]
    filterset_fields = ["status"]
