"""Tests for AuditService, audit history models, CSV/JSON exports, and audit views."""
from __future__ import annotations

import json
import uuid

import pytest

from audit.models import AuditLog, DownloadHistory, LoginHistory, UploadHistory
from audit.reports import export_audit_logs_csv, export_audit_logs_json
from audit.services import AuditService


@pytest.mark.django_db
class TestAuditServiceAndReports:
    def test_record_upload_and_download_create_history_and_audit_logs(self, editor_user):
        fid = uuid.uuid4()
        AuditService.record_upload(
            user=editor_user,
            file_id=fid,
            filename="contract.pdf",
            file_size=2048,
            sha256="a" * 64,
            ip_address="10.0.0.2",
        )
        AuditService.record_download(
            user=editor_user,
            file_id=fid,
            filename="contract.pdf",
            file_size=2048,
            ip_address="10.0.0.2",
        )
        assert UploadHistory.objects.filter(file_id=fid).exists()
        assert DownloadHistory.objects.filter(file_id=fid).exists()
        assert AuditLog.objects.filter(action="file.uploaded", resource_id=str(fid)).exists()
        assert AuditLog.objects.filter(action="file.downloaded", resource_id=str(fid)).exists()

    def test_record_login_history(self, editor_user):
        AuditService.record_login(
            user=editor_user,
            username=editor_user.username,
            success=True,
            ip_address="127.0.0.1",
        )
        AuditService.record_login(
            user=None,
            username="attacker",
            success=False,
            ip_address="198.51.100.1",
            failure_reason="Bad password",
        )
        assert LoginHistory.objects.filter(success=True).count() == 1
        assert LoginHistory.objects.filter(success=False).count() == 1

    def test_export_audit_logs_csv_and_json(self, editor_user):
        AuditService.log_event(
            category=AuditLog.CATEGORY_FILE,
            action="file.renamed",
            actor=editor_user,
            resource_name="doc.txt",
        )
        logs = AuditLog.objects.all()
        csv_out = export_audit_logs_csv(logs)
        assert "file.renamed" in csv_out
        assert "doc.txt" in csv_out

        json_out = export_audit_logs_json(logs)
        parsed = json.loads(json_out)
        assert len(parsed) >= 1
        assert parsed[0]["action"] == "file.renamed"

    def test_audit_api_rbac_and_exports(self, auth_api_client, admin_api_client, auditor_user, editor_user):
        AuditService.log_event(
            category=AuditLog.CATEGORY_ADMIN,
            action="admin.test",
            actor=editor_user,
        )
        assert auth_api_client.get("/audit/api/logs/").status_code == 403
        assert admin_api_client.get("/audit/api/logs/").status_code == 200
        assert admin_api_client.get("/audit/api/logs/export_csv/").status_code == 200
        assert admin_api_client.get("/audit/api/logs/export_json/").status_code == 200

        from rest_framework.test import APIClient

        aud_client = APIClient()
        aud_client.force_authenticate(user=auditor_user)
        assert aud_client.get("/audit/api/logs/").status_code == 200
