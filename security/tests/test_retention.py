"""Tests for ComplianceRetentionService."""

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from files.models import FileTag
from files.services import FileService
from security.retention import ComplianceRetentionService

User = get_user_model()


@pytest.mark.django_db
def test_legal_hold_blocks_purge():
    user = User.objects.create_user(
        username="retuser",
        email="retuser@example.com",
        password="StrongPassword123!",
    )
    record = FileService.upload_file(
        owner=user,
        uploaded_file=SimpleUploadedFile("contract.pdf", b"%PDF-1.4\n%%EOF"),
    )
    decision_open = ComplianceRetentionService.evaluate_purge_eligibility(record)
    assert decision_open.can_purge is True

    FileTag.objects.create(file=record, name="legal-hold")
    decision_held = ComplianceRetentionService.evaluate_purge_eligibility(record)
    assert decision_held.can_purge is False
    assert any("legal-hold" in r for r in decision_held.reasons)

    summary = ComplianceRetentionService.build_compliance_summary(user)
    assert summary["total_files"] == 1
    assert summary["legal_hold_files"] == 1


@pytest.mark.django_db
def test_min_retention_days_blocks_early_purge():
    user = User.objects.create_user(
        username="retuser2",
        email="retuser2@example.com",
        password="StrongPassword123!",
    )
    record = FileService.upload_file(
        owner=user,
        uploaded_file=SimpleUploadedFile("ledger.csv", b"a,b\n1,2\n"),
    )
    decision = ComplianceRetentionService.evaluate_purge_eligibility(record, min_retention_days=30)
    assert decision.can_purge is False
    assert any("30-day retention" in r for r in decision.reasons)
