"""Tests verifying all 20 required CloudVault frontend web pages."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from files.services import FileService


@pytest.mark.django_db
class TestAllWebPages:
    @pytest.mark.parametrize(
        "url",
        [
            "/",
            "/auth/login/",
            "/auth/register/",
            "/auth/password-reset/",
            "/auth/password-reset/confirm/",
        ],
    )
    def test_public_pages_return_200(self, client, url):
        resp = client.get(url)
        assert resp.status_code == 200

    @pytest.mark.parametrize(
        "url",
        [
            "/dashboard/",
            "/files/",
            "/files/recent/",
            "/files/favorites/",
            "/folders/",
            "/sharing/files/",
            "/sharing/folders/",
            "/recyclebin/",
            "/collaboration/",
            "/analytics/",
            "/notifications/",
            "/users/settings/",
            "/search/",
        ],
    )
    def test_authenticated_user_pages_return_200_and_redirect_anonymous(self, client, web_client, url):
        anon_resp = client.get(url)
        assert anon_resp.status_code == 302
        auth_resp = web_client.get(url)
        assert auth_resp.status_code == 200

    def test_file_preview_and_version_history_pages(self, web_client, editor_user, sample_text_file):
        rec = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        assert web_client.get(f"/previews/{rec.id}/").status_code == 200
        assert web_client.get(f"/versioning/{rec.id}/").status_code == 200

    @pytest.mark.parametrize(
        "url",
        [
            "/administration/",
            "/audit/",
            "/backups/",
        ],
    )
    def test_admin_pages_enforce_rbac(self, web_client, admin_user, url):
        # Regular editor gets 403
        assert web_client.get(url).status_code == 403

        from django.test import Client

        admin_c = Client()
        admin_c.force_login(admin_user)
        assert admin_c.get(url).status_code == 200
