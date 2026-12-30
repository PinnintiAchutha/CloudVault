"""Enterprise compliance retention and legal-hold evaluation helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Dict, List

from django.utils import timezone


@dataclass
class RetentionDecision:
    """Result of evaluating whether a file can be permanently purged."""

    can_purge: bool
    reasons: List[str]


class ComplianceRetentionService:
    """Evaluates retention windows and legal-hold tags before permanent deletion."""

    LEGAL_HOLD_TAGS = {"legal-hold", "compliance-hold", "audit-freeze"}

    @classmethod
    def evaluate_purge_eligibility(
        cls,
        file_record,
        min_retention_days: int = 0,
    ) -> RetentionDecision:
        """Return whether a FileRecord is eligible for permanent deletion."""
        reasons: List[str] = []

        tag_names = {
            tag.name.strip().lower()
            for tag in file_record.tags.all()
        }
        held_tags = sorted(tag_names & cls.LEGAL_HOLD_TAGS)
        if held_tags:
            reasons.append(f"Active legal-hold tag(s): {', '.join(held_tags)}")

        if min_retention_days > 0:
            cutoff = file_record.created_at + timedelta(days=min_retention_days)
            if timezone.now() < cutoff:
                reasons.append(
                    f"Within minimum {min_retention_days}-day retention window until {cutoff.isoformat()}"
                )

        return RetentionDecision(can_purge=len(reasons) == 0, reasons=reasons)

    @classmethod
    def build_compliance_summary(cls, user) -> Dict[str, object]:
        """Summarize legal-hold files and retention status for a user."""
        from files.models import FileRecord

        qs = FileRecord.objects.filter(owner=user)
        total_files = qs.count()
        held_files = qs.filter(tags__name__in=list(cls.LEGAL_HOLD_TAGS)).distinct().count()
        trashed_files = qs.filter(is_deleted=True).count()
        return {
            "total_files": total_files,
            "legal_hold_files": held_files,
            "trashed_files": trashed_files,
        }
