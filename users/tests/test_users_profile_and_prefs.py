"""Tests for user profile, preferences, theme toggling, and activity history."""
from __future__ import annotations

import pytest

from users.models import UserActivity, UserPreferences, UserProfile
from users.services import UserService


@pytest.mark.django_db
class TestUserServiceAndAPIs:
    def test_profile_and_preferences_auto_created(self, editor_user):
        assert UserProfile.objects.filter(user=editor_user).exists()
        assert UserPreferences.objects.filter(user=editor_user).exists()

    def test_update_profile_records_activity(self, editor_user):
        profile = UserService.update_profile(
            editor_user,
            {"first_name": "Jane", "department": "Security", "job_title": "Lead"},
        )
        editor_user.refresh_from_db()
        assert editor_user.first_name == "Jane"
        assert profile.department == "Security"
        assert UserActivity.objects.filter(user=editor_user, action="user.profile_updated").exists()

    def test_toggle_theme_switches_light_and_dark(self, editor_user):
        assert UserService.toggle_theme(editor_user) == "dark"
        assert UserService.toggle_theme(editor_user) == "light"

    def test_api_profile_and_preferences_endpoints(self, auth_api_client):
        resp = auth_api_client.patch(
            "/users/api/profile/",
            {"department": "Engineering", "location": "NYC"},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.data["department"] == "Engineering"

        pref_resp = auth_api_client.patch(
            "/users/api/preferences/",
            {"theme": "dark", "items_per_page": 50},
            format="json",
        )
        assert pref_resp.status_code == 200
        assert pref_resp.data["theme"] == "dark"

        toggle_resp = auth_api_client.post("/users/api/preferences/toggle-theme/")
        assert toggle_resp.status_code == 200
        assert toggle_resp.data["theme"] == "light"

        act_resp = auth_api_client.get("/users/api/activity/")
        assert act_resp.status_code == 200
        assert len(act_resp.data) >= 1

    def test_settings_web_page_renders(self, web_client):
        resp = web_client.get("/users/settings/")
        assert resp.status_code == 200
        assert b"Account Settings" in resp.content
