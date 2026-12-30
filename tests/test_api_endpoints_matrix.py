"""Comprehensive DRF API contract tests across all CloudVault endpoints."""
from __future__ import annotations

import pytest


@pytest.mark.django_db
class TestAPIEndpointsMatrix:
    @pytest.mark.parametrize(
        "endpoint",
        [
            "/auth/api/me/",
            "/auth/api/sessions/",
            "/users/api/profile/",
            "/users/api/preferences/",
            "/users/api/activity/",
            "/folders/api/items/",
            "/folders/api/items/tree/",
            "/files/api/items/",
            "/storage/api/summary/",
            "/storage/api/by-category/",
            "/storage/api/duplicates/",
            "/storage/api/large-files/",
            "/storage/api/optimization/",
            "/storage/api/alerts/",
            "/analytics/api/overview/",
            "/sharing/api/files/",
            "/sharing/api/folders/",
            "/search/api/query/",
            "/search/api/history/",
            "/search/api/frequent/",
            "/recyclebin/api/items/",
            "/collaboration/api/teams/",
            "/notifications/api/items/",
            "/notifications/api/items/unread_count/",
        ],
    )
    def test_authenticated_api_endpoints_require_auth_and_return_200(self, api_client, auth_api_client, endpoint):
        unauth = api_client.get(endpoint)
        assert unauth.status_code in (401, 403)
        authed = auth_api_client.get(endpoint)
        assert authed.status_code == 200

    @pytest.mark.parametrize(
        "endpoint",
        [
            "/security/api/policies/",
            "/security/api/ip-blocklist/",
            "/security/api/alerts/",
            "/security/api/integrity-checks/",
            "/audit/api/logs/",
            "/audit/api/downloads/",
            "/audit/api/uploads/",
            "/audit/api/logins/",
            "/backups/api/records/",
            "/backups/api/schedules/",
            "/administration/api/overview/",
        ],
    )
    def test_admin_api_endpoints_block_editor_and_allow_admin(self, auth_api_client, admin_api_client, endpoint):
        assert auth_api_client.get(endpoint).status_code == 403
        assert admin_api_client.get(endpoint).status_code == 200

    def test_openapi_schema_and_swagger_ui_available(self, auth_api_client):
        assert auth_api_client.get("/api/schema/").status_code == 200
        assert auth_api_client.get("/api/docs/").status_code == 200
