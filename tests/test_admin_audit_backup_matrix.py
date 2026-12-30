"""Parametrized audit, backup, and administration matrix tests."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from administration.services import AdminDashboardService
from audit.models import AuditLog
from audit.reports import export_audit_logs_csv, export_audit_logs_json
from audit.services import AuditService
from backups.models import BackupRecord
from backups.services import BackupService
from core.constants import ROLE_ADMIN, ROLE_AUDITOR, ROLE_EDITOR, ROLE_MANAGER, ROLE_VIEWER
from files.services import FileService


@pytest.mark.django_db
class TestAdminAuditBackupMatrix:
    @pytest.mark.parametrize(
        "category",
        [
            AuditLog.CATEGORY_AUTH,
            AuditLog.CATEGORY_FILE,
            AuditLog.CATEGORY_FOLDER,
            AuditLog.CATEGORY_SHARE,
            AuditLog.CATEGORY_PERMISSION,
            AuditLog.CATEGORY_BACKUP,
            AuditLog.CATEGORY_ADMIN,
            AuditLog.CATEGORY_SECURITY,
        ],
    )
    def test_audit_log_categories_and_exports(self, editor_user, category):
        AuditService.log_event(
            category=category,
            action=f"{category}.test_event",
            actor=editor_user,
            resource_name="res.txt",
        )
        qs = AuditLog.objects.filter(category=category)
        assert qs.count() == 1
        assert f"{category}.test_event" in export_audit_logs_csv(qs)
        assert f"{category}.test_event" in export_audit_logs_json(qs)

    @pytest.mark.parametrize(
        "backup_type",
        [BackupRecord.TYPE_FULL, BackupRecord.TYPE_DATABASE, BackupRecord.TYPE_FILES],
    )
    def test_all_backup_types_create_and_verify(self, admin_user, editor_user, backup_type):
        FileService.upload_file(
            owner=editor_user, uploaded_file=SimpleUploadedFile("bk.txt", b"backup data")
        )
        rec = BackupService.create_backup(
            created_by=admin_user, name=f"bk_{backup_type}", backup_type=backup_type
        )
        assert rec.status == BackupRecord.STATUS_COMPLETED
        verified = BackupService.verify_backup(rec, actor=admin_user)
        assert verified.status == BackupRecord.STATUS_VERIFIED

    @pytest.mark.parametrize("role", [ROLE_ADMIN, ROLE_MANAGER, ROLE_EDITOR, ROLE_VIEWER, ROLE_AUDITOR])
    def test_admin_can_assign_all_roles(self, admin_user, editor_user, role):
        AdminDashboardService.set_user_role(admin_user, editor_user, role)
        editor_user.refresh_from_db()
        assert editor_user.role == role
