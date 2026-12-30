"""Web and DRF API views for Backup and Recovery management."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from authentication.permissions import role_required
from backups.models import BackupRecord, BackupSchedule, RestoreRecord
from backups.serializers import (
    BackupRecordSerializer,
    BackupScheduleSerializer,
    RestoreRecordSerializer,
)
from backups.services import BackupService
from core.constants import ROLE_ADMIN
from core.exceptions import CloudVaultError
from core.permissions import IsAdminUserRole
from core.utils import get_client_ip


@login_required
@role_required(ROLE_ADMIN)
def backup_management_page(request):
    if request.method == "POST":
        action_type = request.POST.get("action")
        try:
            if action_type == "create_backup":
                BackupService.create_backup(
                    created_by=request.user,
                    name=request.POST.get("name", ""),
                    backup_type=request.POST.get("backup_type", BackupRecord.TYPE_FULL),
                    ip_address=get_client_ip(request),
                )
                messages.success(request, "Backup created successfully.")
            elif action_type == "verify_backup":
                rec = get_object_or_404(BackupRecord, id=request.POST.get("backup_id"))
                BackupService.verify_backup(rec, actor=request.user)
                messages.success(request, f"Backup '{rec.name}' verified successfully.")
            elif action_type == "restore_backup":
                rec = get_object_or_404(BackupRecord, id=request.POST.get("backup_id"))
                BackupService.restore_backup_safely(
                    rec, restored_by=request.user, ip_address=get_client_ip(request)
                )
                messages.success(request, f"Backup '{rec.name}' restored safely to staging.")
        except CloudVaultError as exc:
            messages.error(request, exc.message)
        return redirect("backup_management")

    backups = BackupRecord.objects.all()[:50]
    schedules = BackupSchedule.objects.all()
    restores = RestoreRecord.objects.select_related("backup").all()[:20]
    return render(
        request,
        "backups/index.html",
        {"backups": backups, "schedules": schedules, "restores": restores},
    )


class BackupRecordViewSet(viewsets.ModelViewSet):
    queryset = BackupRecord.objects.all()
    serializer_class = BackupRecordSerializer
    permission_classes = [IsAdminUserRole]

    def create(self, request, *args, **kwargs):
        rec = BackupService.create_backup(
            created_by=request.user,
            name=request.data.get("name", ""),
            backup_type=request.data.get("backup_type", BackupRecord.TYPE_FULL),
            ip_address=get_client_ip(request),
        )
        return Response(BackupRecordSerializer(rec).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        rec = self.get_object()
        verified = BackupService.verify_backup(rec, actor=request.user)
        return Response(BackupRecordSerializer(verified).data)

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        rec = self.get_object()
        restore_rec = BackupService.restore_backup_safely(
            rec,
            restored_by=request.user,
            overwrite_missing_only=bool(request.data.get("overwrite_missing_only", True)),
            ip_address=get_client_ip(request),
        )
        return Response(RestoreRecordSerializer(restore_rec).data)


class BackupScheduleViewSet(viewsets.ModelViewSet):
    queryset = BackupSchedule.objects.all()
    serializer_class = BackupScheduleSerializer
    permission_classes = [IsAdminUserRole]
