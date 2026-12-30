"""Tests for SearchService, local FTS5 indexing, filters, and search history."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from files.operations import FileOperationsService
from files.services import FileService
from search.models import SearchHistory
from search.services import SearchService


@pytest.mark.django_db
class TestSearchService:
    def test_search_by_filename_content_extension_and_tag(self, editor_user):
        f1 = FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("quarterly_budget.txt", b"Revenue exceeded expectations in Q4."),
        )
        FileOperationsService.add_tag(editor_user, f1, "finance")
        FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("notes.md", b"Engineering sprint notes"),
        )

        # Search by full-text content
        res_text = SearchService.search_files(editor_user, query="expectations")
        assert [r.id for r in res_text] == [f1.id]

        # Search by extension
        res_ext = SearchService.search_files(editor_user, extension=".md")
        assert res_ext.count() == 1

        # Search by tag
        res_tag = SearchService.search_files(editor_user, tag="finance")
        assert [r.id for r in res_tag] == [f1.id]

        # Search history recorded
        assert SearchHistory.objects.filter(user=editor_user).count() >= 3

    def test_search_size_range_and_api(self, auth_api_client, editor_user):
        FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile("small.txt", b"hi"))
        FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile("big.txt", b"x" * 200))

        res = SearchService.search_files(editor_user, min_size=100, max_size=500)
        assert res.count() == 1
        assert res.first().name == "big.txt"

        api_resp = auth_api_client.get("/search/api/query/?q=big")
        assert api_resp.status_code == 200
        assert len(api_resp.data) == 1
