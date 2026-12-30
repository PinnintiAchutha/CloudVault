"""DRF serializers for security endpoints."""
from __future__ import annotations

from rest_framework import serializers

from security.models import (
    FileIntegrityCheck,
    IPBlocklist,
    SecurityPolicy,
    SuspiciousActivityAlert,
)


class SecurityPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = SecurityPolicy
        fields = "__all__"


class IPBlocklistSerializer(serializers.ModelSerializer):
    class Meta:
        model = IPBlocklist
        fields = "__all__"


class SuspiciousActivityAlertSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True, default=None)

    class Meta:
        model = SuspiciousActivityAlert
        fields = [
            "id",
            "username",
            "event_type",
            "severity",
            "ip_address",
            "description",
            "details",
            "is_resolved",
            "resolved_at",
            "created_at",
        ]


class FileIntegrityCheckSerializer(serializers.ModelSerializer):
    class Meta:
        model = FileIntegrityCheck
        fields = "__all__"
