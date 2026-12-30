"""Tests for AnalyticsService and storage analytics views/APIs."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from analytics.services import AnalyticsService
from files.services import FileService
from folders.services import FolderService


@pytest.mark.django_db
class TestAnalyticsService:
    def test_full_analytics_payload_and_folder_breakdown(self, editor_user):
        folder = FolderService.create_folder(owner=editor_user, name="Work")
        FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("doc.txt", b"analytics test"),
            folder=folder,
        )
        payload = AnalyticsService.full_analytics_payload(editor_user)
        assert payload["summary"]["file_count"] == 1
        assert len(payload["by_folder"]) >= 1
        assert len(payload["activity_trend"]["labels"]) == 14

    def test_analytics_api_and_web_page(self, auth_api_client, web_client):
        assert auth_api_client.get("/analytics/api/overview/").status_code == 200
        assert web_client.get("/analytics/").status_code == 200
