"""Parametrized document preview and metadata extraction matrix tests."""
from __future__ import annotations

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from files.services import FileService
from previews.services import PreviewService


@pytest.mark.django_db
class TestPreviewAndMetadataMatrix:
    @pytest.mark.parametrize(
        "filename,content",
        [
            ("plain.txt", b"Hello CloudVault"),
            ("guide.md", b"# Heading\nBody text"),
            ("app.log", b"[INFO] Server started"),
            ("data.json", b'{"ok": true}'),
            ("config.yaml", b"storage: local\n"),
            ("settings.ini", b"[core]\ndebug=false\n"),
            ("script.py", b"print('cloudvault')\n"),
            ("style.css", b"body { margin: 0; }\n"),
            ("index.html", b"<h1>CloudVault</h1>"),
            ("query.sql", b"SELECT 1;"),
            ("feed.xml", b"<root><ok>1</ok></root>"),
        ],
    )
    def test_text_and_code_preview_matrix(self, editor_user, filename, content):
        rec = FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile(filename, content))
        res = PreviewService.get_file_preview(editor_user, rec)
        assert res["preview"]["supported"] is True
        assert res["preview"]["kind"] == "text"
        assert len(res["preview"]["content"]) > 0

    @pytest.mark.parametrize("img_format,ext", [("PNG", ".png"), ("JPEG", ".jpg"), ("GIF", ".gif"), ("WEBP", ".webp")])
    def test_image_formats_preview_and_dimensions(self, editor_user, img_format, ext):
        from PIL import Image

        buf = io.BytesIO()
        Image.new("RGB", (32, 24), color=(10, 20, 30)).save(buf, format=img_format)
        rec = FileService.upload_file(
            owner=editor_user, uploaded_file=SimpleUploadedFile(f"img{ext}", buf.getvalue())
        )
        assert rec.extracted_metadata.width == 32
        assert rec.extracted_metadata.height == 24
        res = PreviewService.get_file_preview(editor_user, rec)
        assert res["preview"]["supported"] is True
        assert res["preview"]["kind"] == "image"

    @pytest.mark.parametrize("ext,sep", [(".csv", ","), (".tsv", "\t")])
    def test_delimited_table_preview(self, editor_user, ext, sep):
        raw = f"col1{sep}col2\nval1{sep}val2\n".encode()
        rec = FileService.upload_file(owner=editor_user, uploaded_file=SimpleUploadedFile(f"tbl{ext}", raw))
        res = PreviewService.get_file_preview(editor_user, rec)
        assert res["preview"]["kind"] == "table"
        assert res["preview"]["headers"] == ["col1", "col2"]
        assert res["preview"]["rows"] == [["val1", "val2"]]
