"""Admin registration for security models."""
from django.contrib import admin

from security.models import (
    FileIntegrityCheck,
    IPBlocklist,
    SecurityPolicy,
    SuspiciousActivityAlert,
)


@admin.register(SecurityPolicy)
class SecurityPolicyAdmin(admin.ModelAdmin):
    list_display = ("name", "max_upload_size_bytes", "max_failed_logins", "is_active")


@admin.register(IPBlocklist)
class IPBlocklistAdmin(admin.ModelAdmin):
    list_display = ("ip_address", "reason", "is_active", "expires_at")
    list_filter = ("is_active",)


@admin.register(SuspiciousActivityAlert)
class SuspiciousActivityAlertAdmin(admin.ModelAdmin):
    list_display = ("event_type", "severity", "user", "ip_address", "is_resolved", "created_at")
    list_filter = ("severity", "is_resolved")


@admin.register(FileIntegrityCheck)
class FileIntegrityCheckAdmin(admin.ModelAdmin):
    list_display = ("filename", "status", "expected_sha256", "created_at")
    list_filter = ("status",)
