"""Local document preview engine supporting PDF, images, text, CSV, DOCX, and XLSX."""
from __future__ import annotations

import base64
import csv
from pathlib import Path

from core.constants import (
    PREVIEWABLE_CSV_EXTENSIONS,
    PREVIEWABLE_DOCX_EXTENSIONS,
    PREVIEWABLE_IMAGE_EXTENSIONS,
    PREVIEWABLE_PDF_EXTENSIONS,
    PREVIEWABLE_TEXT_EXTENSIONS,
    PREVIEWABLE_XLSX_EXTENSIONS,
)

MAX_PREVIEW_TEXT_BYTES = 200_000
MAX_PREVIEW_ROWS = 200


class PreviewEngine:
    """Renders safe local previews for supported document types."""

    @staticmethod
    def generate_preview(disk_path: Path, extension: str, page: int = 1) -> dict:
        ext = extension.lower()
        if not disk_path.exists():
            return {"supported": False, "kind": "error", "error": "File payload missing on disk."}

        try:
            if ext in PREVIEWABLE_IMAGE_EXTENSIONS:
                return PreviewEngine._preview_image(disk_path, ext)
            if ext in PREVIEWABLE_PDF_EXTENSIONS:
                return PreviewEngine._preview_pdf(disk_path, page)
            if ext in PREVIEWABLE_CSV_EXTENSIONS:
                return PreviewEngine._preview_csv(disk_path, ext)
            if ext in PREVIEWABLE_DOCX_EXTENSIONS:
                return PreviewEngine._preview_docx(disk_path)
            if ext in PREVIEWABLE_XLSX_EXTENSIONS:
                return PreviewEngine._preview_xlsx(disk_path)
            if ext in PREVIEWABLE_TEXT_EXTENSIONS:
                return PreviewEngine._preview_text(disk_path)
            return {
                "supported": False,
                "kind": "unsupported",
                "error": f"Preview is not supported for '{ext or 'this'}' files. Download to view.",
            }
        except Exception as exc:
            return {
                "supported": False,
                "kind": "error",
                "error": f"Unable to render preview: {exc}",
            }

    @staticmethod
    def _preview_image(disk_path: Path, ext: str) -> dict:
        mime = "image/svg+xml" if ext == ".svg" else f"image/{ext.lstrip('.')}"
        if ext == ".jpg":
            mime = "image/jpeg"
        raw = disk_path.read_bytes()
        b64 = base64.b64encode(raw).decode("ascii")
        return {
            "supported": True,
            "kind": "image",
            "data_uri": f"data:{mime};base64,{b64}",
        }

    @staticmethod
    def _preview_pdf(disk_path: Path, page: int = 1) -> dict:
        import fitz

        with fitz.open(str(disk_path)) as doc:
            total_pages = len(doc)
            if total_pages == 0:
                return {"supported": False, "kind": "error", "error": "PDF has no pages."}
            page_idx = max(0, min(page - 1, total_pages - 1))
            pdf_page = doc[page_idx]
            pix = pdf_page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
            png_bytes = pix.tobytes("png")
            b64 = base64.b64encode(png_bytes).decode("ascii")
            return {
                "supported": True,
                "kind": "pdf",
                "page": page_idx + 1,
                "total_pages": total_pages,
                "data_uri": f"data:image/png;base64,{b64}",
                "text_excerpt": pdf_page.get_text("text")[:4000],
            }

    @staticmethod
    def _preview_text(disk_path: Path) -> dict:
        with open(disk_path, "rb") as fh:
            raw = fh.read(MAX_PREVIEW_TEXT_BYTES)
        text = raw.decode("utf-8", errors="replace")
        return {
            "supported": True,
            "kind": "text",
            "content": text,
            "truncated": disk_path.stat().st_size > MAX_PREVIEW_TEXT_BYTES,
        }

    @staticmethod
    def _preview_csv(disk_path: Path, ext: str) -> dict:
        delimiter = "\t" if ext == ".tsv" else ","
        rows = []
        with open(disk_path, "r", encoding="utf-8", errors="replace", newline="") as fh:
            reader = csv.reader(fh, delimiter=delimiter)
            for idx, row in enumerate(reader):
                if idx >= MAX_PREVIEW_ROWS:
                    break
                rows.append(row)
        headers = rows[0] if rows else []
        body = rows[1:] if len(rows) > 1 else []
        return {
            "supported": True,
            "kind": "table",
            "headers": headers,
            "rows": body,
        }

    @staticmethod
    def _preview_docx(disk_path: Path) -> dict:
        import docx

        doc = docx.Document(str(disk_path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        tables = []
        for tbl in doc.tables[:5]:
            tables.append([[cell.text.strip() for cell in row.cells] for row in tbl.rows[:30]])
        return {
            "supported": True,
            "kind": "docx",
            "paragraphs": paragraphs[:500],
            "tables": tables,
        }

    @staticmethod
    def _preview_xlsx(disk_path: Path) -> dict:
        import openpyxl

        wb = openpyxl.load_workbook(str(disk_path), read_only=True, data_only=True)
        sheets = []
        for name in wb.sheetnames[:10]:
            ws = wb[name]
            rows = []
            for idx, row in enumerate(ws.iter_rows(values_only=True)):
                if idx >= MAX_PREVIEW_ROWS:
                    break
                rows.append(["" if v is None else str(v) for v in row])
            sheets.append({"name": name, "rows": rows})
        wb.close()
        return {
            "supported": True,
            "kind": "xlsx",
            "sheets": sheets,
        }
