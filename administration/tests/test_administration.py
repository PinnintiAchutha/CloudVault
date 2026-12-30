"""Tests for AdminDashboardService and admin RBAC endpoints."""
from __future__ import annotations

import pytest

from administration.services import AdminDashboardService
from core.constants import ROLE_MANAGER


@pytest.mark.django_db
class TestAdministration:
    def test_admin_overview_quota_and_role_updates(self, admin_user, editor_user):
        overview = AdminDashboardService.get_system_overview()
        assert overview["users"]["total"] >= 2

        quota = AdminDashboardService.update_user_quota(admin_user, editor_user, 1024 * 1024 * 100)
        assert quota.quota_bytes == 1024 * 1024 * 100

        AdminDashboardService.set_user_role(admin_user, editor_user, ROLE_MANAGER)
        editor_user.refresh_from_db()
        assert editor_user.role == ROLE_MANAGER

    def test_admin_api_rbac_enforcement(self, auth_api_client, admin_api_client, editor_user):
        assert auth_api_client.get("/administration/api/overview/").status_code == 403
        resp = admin_api_client.get("/administration/api/overview/")
        assert resp.status_code == 200
        assert "disk" in resp.data

        q_resp = admin_api_client.post(
            f"/administration/api/users/{editor_user.id}/quota/",
            {"quota_bytes": 2048000},
            format="json",
        )
        assert q_resp.status_code == 200
        assert q_resp.data["quota_bytes"] == 2048000
