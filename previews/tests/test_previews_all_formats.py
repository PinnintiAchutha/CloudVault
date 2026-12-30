"""Tests for local document previews (PDF, image, text, CSV, DOCX, XLSX, errors)."""
from __future__ import annotations

import io
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from files.services import FileService
from previews.engine import PreviewEngine
from previews.services import PreviewService


@pytest.mark.django_db
class TestPreviewEngineAndService:
    def test_preview_text_csv_and_image(self, editor_user, sample_text_file, sample_csv_file, sample_png_bytes):
        txt_rec = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        csv_rec = FileService.upload_file(owner=editor_user, uploaded_file=sample_csv_file)
        img_rec = FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("pic.png", sample_png_bytes, content_type="image/png"),
        )

        p_txt = PreviewService.get_file_preview(editor_user, txt_rec)
        assert p_txt["preview"]["kind"] == "text"
        assert "CloudVault" in p_txt["preview"]["content"]

        p_csv = PreviewService.get_file_preview(editor_user, csv_rec)
        assert p_csv["preview"]["kind"] == "table"
        assert p_csv["preview"]["headers"] == ["id", "name", "amount"]

        p_img = PreviewService.get_file_preview(editor_user, img_rec)
        assert p_img["preview"]["kind"] == "image"
        assert p_img["preview"]["data_uri"].startswith("data:image/png;base64,")

    def test_preview_pdf_docx_and_xlsx(self, editor_user):
        import docx
        import fitz
        import openpyxl

        # PDF
        pdf_doc = fitz.open()
        page = pdf_doc.new_page()
        page.insert_text((72, 72), "CloudVault PDF Preview Test")
        pdf_bytes = pdf_doc.tobytes()
        pdf_doc.close()
        pdf_rec = FileService.upload_file(
            owner=editor_user, uploaded_file=SimpleUploadedFile("test.pdf", pdf_bytes)
        )
        p_pdf = PreviewService.get_file_preview(editor_user, pdf_rec)
        assert p_pdf["preview"]["kind"] == "pdf"
        assert p_pdf["preview"]["total_pages"] == 1

        # DOCX
        d = docx.Document()
        d.add_paragraph("CloudVault DOCX paragraph")
        dbuf = io.BytesIO()
        d.save(dbuf)
        docx_rec = FileService.upload_file(
            owner=editor_user, uploaded_file=SimpleUploadedFile("test.docx", dbuf.getvalue())
        )
        p_docx = PreviewService.get_file_preview(editor_user, docx_rec)
        assert p_docx["preview"]["kind"] == "docx"
        assert "CloudVault DOCX paragraph" in p_docx["preview"]["paragraphs"]

        # XLSX
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Budget"
        ws.append(["Item", "Cost"])
        ws.append(["Storage", 100])
        xbuf = io.BytesIO()
        wb.save(xbuf)
        xlsx_rec = FileService.upload_file(
            owner=editor_user, uploaded_file=SimpleUploadedFile("test.xlsx", xbuf.getvalue())
        )
        p_xlsx = PreviewService.get_file_preview(editor_user, xlsx_rec)
        assert p_xlsx["preview"]["kind"] == "xlsx"
        assert p_xlsx["preview"]["sheets"][0]["name"] == "Budget"

    def test_unsupported_and_missing_file_error_handling(self, tmp_path: Path):
        bin_path = tmp_path / "archive.bin"
        bin_path.write_bytes(b"\x00\x01\x02")
        res = PreviewEngine.generate_preview(bin_path, ".bin")
        assert res["supported"] is False
        assert res["kind"] == "unsupported"

        missing = PreviewEngine.generate_preview(tmp_path / "nope.txt", ".txt")
        assert missing["supported"] is False
        assert missing["kind"] == "error"
