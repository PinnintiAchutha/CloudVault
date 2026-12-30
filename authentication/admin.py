"""Admin registration for authentication models."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from authentication.models import LocalPasswordResetToken, User, UserSession


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "role", "is_active", "is_staff", "date_joined")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("username", "email", "first_name", "last_name")
    ordering = ("-date_joined",)
    fieldsets = BaseUserAdmin.fieldsets + (
        ("CloudVault Role & Security", {"fields": ("role", "failed_login_attempts", "locked_until", "last_login_ip")}),
    )


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ("user", "ip_address", "device_label", "is_active", "last_activity")
    list_filter = ("is_active",)
    search_fields = ("user__username", "ip_address")


@admin.register(LocalPasswordResetToken)
class LocalPasswordResetTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "expires_at", "used_at", "created_at")
    search_fields = ("user__username", "token")
