"""Admin registration for users app."""
from django.contrib import admin

from users.models import UserActivity, UserPreferences, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "department", "job_title", "location")
    search_fields = ("user__username", "department", "job_title")


@admin.register(UserPreferences)
class UserPreferencesAdmin(admin.ModelAdmin):
    list_display = ("user", "theme", "default_view_mode", "items_per_page")
    list_filter = ("theme", "default_view_mode")


@admin.register(UserActivity)
class UserActivityAdmin(admin.ModelAdmin):
    list_display = ("user", "action", "target_type", "ip_address", "created_at")
    list_filter = ("action", "target_type")
    search_fields = ("user__username", "description")
