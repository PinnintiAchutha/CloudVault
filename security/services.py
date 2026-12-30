"""Security services for integrity verification, policy enforcement, and threat detection."""
from __future__ import annotations

import logging
from pathlib import Path

from django.db.models import Q
from django.utils import timezone

from core.exceptions import SecurityViolationError
from core.utils import compute_sha256_file
from core.validators import ensure_safe_path, sanitize_filename, validate_file_extension, validate_file_size
from security.models import (
    FileIntegrityCheck,
    IPBlocklist,
    SecurityPolicy,
    SuspiciousActivityAlert,
)

logger = logging.getLogger("cloudvault")


class SecurityService:
    """Centralized security enforcement and integrity verification service."""

    @staticmethod
    def get_active_policy() -> SecurityPolicy | None:
        return SecurityPolicy.objects.filter(is_active=True).order_by("-created_at").first()

    @staticmethod
    def is_ip_blocked(ip_address: str) -> bool:
        if not ip_address:
            return False
        now = timezone.now()
        return IPBlocklist.objects.filter(
            ip_address=ip_address,
            is_active=True,
        ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now)).exists()

    @staticmethod
    def validate_upload_security(filename: str, size_bytes: int, ip_address: str | None = None, user=None) -> str:
        """Run full security validation on an incoming file upload."""
        if ip_address and SecurityService.is_ip_blocked(ip_address):
            SecurityService.raise_alert(
                event_type="blocked_ip_upload_attempt",
                severity=SuspiciousActivityAlert.SEVERITY_HIGH,
                description=f"Blocked IP {ip_address} attempted file upload.",
                user=user,
                ip_address=ip_address,
            )
            raise SecurityViolationError("Access denied from blocked IP address.")

        try:
            clean_name = sanitize_filename(filename)
            policy = SecurityService.get_active_policy()
            blocked_exts = frozenset(policy.blocked_extensions) if (policy and policy.blocked_extensions) else None
            validate_file_extension(clean_name, blocked=blocked_exts)
            max_bytes = policy.max_upload_size_bytes if policy else None
            validate_file_size(size_bytes, max_bytes=max_bytes)
            return clean_name
        except SecurityViolationError as exc:
            SecurityService.raise_alert(
                event_type="malicious_upload_blocked",
                severity=SuspiciousActivityAlert.SEVERITY_HIGH,
                description=f"Blocked upload '{filename}': {exc.message}",
                user=user,
                ip_address=ip_address,
                details={"filename": filename, "size_bytes": size_bytes},
            )
            raise

    @staticmethod
    def verify_safe_storage_path(base_dir: Path, relative_or_full: Path) -> Path:
        return ensure_safe_path(base_dir, relative_or_full)

    @staticmethod
    def verify_file_integrity(
        *,
        file_id,
        filename: str,
        expected_sha256: str,
        disk_path: Path,
        checked_by=None,
    ) -> FileIntegrityCheck:
        """Verify on-disk file against its stored SHA-256 checksum."""
        if not disk_path.exists():
            check = FileIntegrityCheck.objects.create(
                file_id=file_id,
                filename=filename,
                expected_sha256=expected_sha256,
                actual_sha256="",
                status=FileIntegrityCheck.STATUS_MISSING,
                checked_by=checked_by,
            )
            SecurityService.raise_alert(
                event_type="file_missing_on_disk",
                severity=SuspiciousActivityAlert.SEVERITY_CRITICAL,
                description=f"File '{filename}' ({file_id}) missing from local storage.",
                user=checked_by,
            )
            return check

        actual = compute_sha256_file(disk_path)
        status_val = (
            FileIntegrityCheck.STATUS_PASSED
            if actual == expected_sha256
            else FileIntegrityCheck.STATUS_MISMATCH
        )
        check = FileIntegrityCheck.objects.create(
            file_id=file_id,
            filename=filename,
            expected_sha256=expected_sha256,
            actual_sha256=actual,
            status=status_val,
            checked_by=checked_by,
        )
        if status_val == FileIntegrityCheck.STATUS_MISMATCH:
            SecurityService.raise_alert(
                event_type="checksum_mismatch",
                severity=SuspiciousActivityAlert.SEVERITY_CRITICAL,
                description=f"SHA-256 mismatch detected for '{filename}' ({file_id}).",
                user=checked_by,
                details={"expected": expected_sha256, "actual": actual},
            )
        return check

    @staticmethod
    def raise_alert(
        *,
        event_type: str,
        severity: str,
        description: str,
        user=None,
        ip_address: str | None = None,
        details: dict | None = None,
    ) -> SuspiciousActivityAlert:
        logger.warning("Security alert [%s/%s]: %s", severity, event_type, description)
        return SuspiciousActivityAlert.objects.create(
            user=user,
            event_type=event_type,
            severity=severity,
            ip_address=ip_address,
            description=description,
            details=details or {},
        )

    @staticmethod
    def resolve_alert(alert: SuspiciousActivityAlert, resolver) -> SuspiciousActivityAlert:
        alert.is_resolved = True
        alert.resolved_by = resolver
        alert.resolved_at = timezone.now()
        alert.save(update_fields=["is_resolved", "resolved_by", "resolved_at", "updated_at"])
        return alert
