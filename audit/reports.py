"""Audit report export utilities (CSV and JSON)."""
from __future__ import annotations

import csv
import io
import json
from typing import Iterable

from audit.models import AuditLog


def export_audit_logs_csv(logs: Iterable[AuditLog]) -> str:
    """Serialize AuditLog queryset to CSV string."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Timestamp",
        "Category",
        "Action",
        "Actor",
        "Resource Type",
        "Resource ID",
        "Resource Name",
        "IP Address",
        "Status",
    ])
    for log in logs:
        writer.writerow([
            log.created_at.isoformat(),
            log.category,
            log.action,
            log.actor_username,
            log.resource_type,
            log.resource_id,
            log.resource_name,
            log.ip_address or "",
            log.status,
        ])
    return buf.getvalue()


def export_audit_logs_json(logs: Iterable[AuditLog]) -> str:
    """Serialize AuditLog queryset to formatted JSON string."""
    data = [
        {
            "id": str(log.id),
            "timestamp": log.created_at.isoformat(),
            "category": log.category,
            "action": log.action,
            "actor": log.actor_username,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "resource_name": log.resource_name,
            "ip_address": log.ip_address,
            "status": log.status,
            "details": log.details,
        }
        for log in logs
    ]
    return json.dumps(data, indent=2)
