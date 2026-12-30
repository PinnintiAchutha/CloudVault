"""Tests for SecurityService, IP blocklist, integrity verification, and security APIs."""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from core.exceptions import SecurityViolationError
from core.utils import compute_sha256_bytes
from security.models import (
    FileIntegrityCheck,
    IPBlocklist,
    SecurityPolicy,
    SuspiciousActivityAlert,
)
from security.services import SecurityService


@pytest.mark.django_db
class TestSecurityService:
    def test_validate_upload_blocks_dangerous_extensions_and_raises_alert(self, editor_user):
        for bad in ("virus.exe", "run.bat", "script.ps1", "shell.sh"):
            with pytest.raises(SecurityViolationError):
                SecurityService.validate_upload_security(bad, 100, ip_address="192.168.1.50", user=editor_user)
        assert SuspiciousActivityAlert.objects.filter(event_type="malicious_upload_blocked").count() == 4

    def test_validate_upload_blocks_ip_on_blocklist(self, editor_user):
        IPBlocklist.objects.create(ip_address="203.0.113.99", reason="Brute force", is_active=True)
        with pytest.raises(SecurityViolationError):
            SecurityService.validate_upload_security("safe.pdf", 100, ip_address="203.0.113.99", user=editor_user)
        assert SuspiciousActivityAlert.objects.filter(event_type="blocked_ip_upload_attempt").exists()

    def test_verify_file_integrity_passed_mismatch_missing(self, tmp_path: Path, editor_user):
        payload = b"enterprise-integrity-test"
        expected = compute_sha256_bytes(payload)
        file_path = tmp_path / "good.txt"
        file_path.write_bytes(payload)

        passed = SecurityService.verify_file_integrity(
            file_id=uuid.uuid4(),
            filename="good.txt",
            expected_sha256=expected,
            disk_path=file_path,
            checked_by=editor_user,
        )
        assert passed.status == FileIntegrityCheck.STATUS_PASSED

        file_path.write_bytes(b"tampered-content")
        mismatch = SecurityService.verify_file_integrity(
            file_id=uuid.uuid4(),
            filename="good.txt",
            expected_sha256=expected,
            disk_path=file_path,
            checked_by=editor_user,
        )
        assert mismatch.status == FileIntegrityCheck.STATUS_MISMATCH
        assert SuspiciousActivityAlert.objects.filter(event_type="checksum_mismatch").exists()

        missing = SecurityService.verify_file_integrity(
            file_id=uuid.uuid4(),
            filename="gone.txt",
            expected_sha256=expected,
            disk_path=tmp_path / "missing.txt",
            checked_by=editor_user,
        )
        assert missing.status == FileIntegrityCheck.STATUS_MISSING

    def test_security_policy_custom_max_size(self, editor_user):
        SecurityPolicy.objects.create(name="Strict", max_upload_size_bytes=500, is_active=True)
        assert SecurityService.validate_upload_security("ok.txt", 400, user=editor_user) == "ok.txt"
        with pytest.raises(Exception):
            SecurityService.validate_upload_security("big.txt", 1000, user=editor_user)

    def test_security_api_permissions_and_alert_resolution(self, auth_api_client, admin_api_client, editor_user):
        alert = SecurityService.raise_alert(
            event_type="test_alert",
            severity=SuspiciousActivityAlert.SEVERITY_HIGH,
            description="Test alert",
            user=editor_user,
        )
        assert auth_api_client.get("/security/api/alerts/").status_code == 403
        assert admin_api_client.get("/security/api/alerts/").status_code == 200
        res = admin_api_client.post(f"/security/api/alerts/{alert.id}/resolve/")
        assert res.status_code == 200
        assert res.data["is_resolved"] is True
