"""Parametrized search filter matrix tests."""
from __future__ import annotations

from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from files.operations import FileOperationsService
from files.services import FileService
from folders.services import FolderService
from search.services import SearchService


@pytest.mark.django_db
class TestSearchFiltersMatrix:
    @pytest.mark.parametrize(
        "filename,content,query,expected_found",
        [
            ("alpha_report.txt", b"Annual revenue report", "revenue", True),
            ("alpha_report.txt", b"Annual revenue report", "alpha", True),
            ("alpha_report.txt", b"Annual revenue report", "nonexistent_xyz", False),
            ("budget_2026.csv", b"dept,amount\neng,50000", "50000", True),
            ("readme.md", b"# CloudVault Guide\nLocal storage.", "CloudVault", True),
            ("schema.sql", b"CREATE TABLE files (id INT);", "CREATE", True),
            ("config.json", b'{"storage": "local"}', "local", True),
            ("notes.log", b"INFO: integrity check passed", "integrity", True),
        ],
    )
    def test_full_text_and_filename_search_matrix(self, editor_user, filename, content, query, expected_found):
        f = FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile(filename, content))
        res = SearchService.search_files(editor_user, query=query, record_history=False)
        found_ids = [r.id for r in res]
        assert (f.id in found_ids) is expected_found

    @pytest.mark.parametrize(
        "ext,category",
        [
            (".txt", "documents"),
            (".md", "documents"),
            (".csv", "spreadsheets"),
            (".json", "code"),
            (".sql", "code"),
            (".py", "code"),
            (".css", "code"),
            (".html", "code"),
        ],
    )
    def test_search_by_extension_and_category(self, editor_user, ext, category):
        f = FileService.upload_file(
            owner=editor_user, uploaded_file=SimpleUploadedFile(f"sample{ext}", b"content")
        )
        by_ext = SearchService.search_files(editor_user, extension=ext, record_history=False)
        by_cat = SearchService.search_files(editor_user, category=category, record_history=False)
        assert f.id in [x.id for x in by_ext]
        assert f.id in [x.id for x in by_cat]

    def test_search_by_folder_owner_and_date_range(self, editor_user):
        folder = FolderService.create_folder(owner=editor_user, name="SearchFolder")
        f = FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("dated.txt", b"dated"),
            folder=folder,
        )
        FileOperationsService.add_tag(editor_user, f, "compliance")
        now = timezone.now()
        res = SearchService.search_files(
            editor_user,
            folder_id=folder.id,
            owner_username=editor_user.username,
            date_from=now - timedelta(hours=1),
            date_to=now + timedelta(hours=1),
            tag="compliance",
        )
        assert [r.id for r in res] == [f.id]
