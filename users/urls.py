"""URL routing for users web and API endpoints."""
from __future__ import annotations

from django.urls import path

from users import views

urlpatterns = [
    path("settings/", views.settings_page, name="user_settings"),
    path("api/profile/", views.UserProfileAPIView.as_view(), name="api_user_profile"),
    path("api/preferences/", views.UserPreferencesAPIView.as_view(), name="api_user_preferences"),
    path("api/preferences/toggle-theme/", views.ToggleThemeAPIView.as_view(), name="api_toggle_theme"),
    path("api/activity/", views.UserActivityListAPIView.as_view(), name="api_user_activity"),
]
