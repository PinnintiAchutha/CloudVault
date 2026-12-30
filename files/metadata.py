"""Local metadata extraction for images, PDFs, DOCX, XLSX, CSV, and text files."""
from __future__ import annotations

import csv
import logging
from pathlib import Path

from core.constants import (
    PREVIEWABLE_CSV_EXTENSIONS,
    PREVIEWABLE_DOCX_EXTENSIONS,
    PREVIEWABLE_IMAGE_EXTENSIONS,
    PREVIEWABLE_PDF_EXTENSIONS,
    PREVIEWABLE_TEXT_EXTENSIONS,
    PREVIEWABLE_XLSX_EXTENSIONS,
)

logger = logging.getLogger("cloudvault")


def extract_metadata_for_path(file_path: Path, extension: str) -> dict:
    """
    Extract structured metadata from a local file without external APIs.

    Returns a dictionary matching FileMetadata fields.
    """
    ext = extension.lower()
    meta: dict = {
        "width": None,
        "height": None,
        "page_count": None,
        "word_count": None,
        "sheet_count": None,
        "row_count": None,
        "encoding": "",
        "author": "",
        "title": "",
        "extra": {},
    }
    try:
        if ext in PREVIEWABLE_IMAGE_EXTENSIONS and ext != ".svg":
            from PIL import Image

            with Image.open(file_path) as img:
                meta["width"], meta["height"] = img.size
                meta["extra"] = {"format": img.format, "mode": img.mode}
        elif ext in PREVIEWABLE_PDF_EXTENSIONS:
            import fitz  # PyMuPDF

            with fitz.open(str(file_path)) as doc:
                meta["page_count"] = len(doc)
                pdf_meta = doc.metadata or {}
                meta["author"] = (pdf_meta.get("author") or "")[:255]
                meta["title"] = (pdf_meta.get("title") or "")[:255]
                words = 0
                for page in doc[:10]:
                    words += len(page.get_text("text").split())
                meta["word_count"] = words
        elif ext in PREVIEWABLE_DOCX_EXTENSIONS:
            import docx

            document = docx.Document(str(file_path))
            meta["page_count"] = max(1, len(document.sections))
            meta["word_count"] = sum(len(p.text.split()) for p in document.paragraphs)
            if document.core_properties:
                meta["author"] = (document.core_properties.author or "")[:255]
                meta["title"] = (document.core_properties.title or "")[:255]
        elif ext in PREVIEWABLE_XLSX_EXTENSIONS:
            import openpyxl

            wb = openpyxl.load_workbook(str(file_path), read_only=True, data_only=True)
            meta["sheet_count"] = len(wb.sheetnames)
            total_rows = 0
            for sheet_name in wb.sheetnames[:5]:
                ws = wb[sheet_name]
                total_rows += ws.max_row or 0
            meta["row_count"] = total_rows
            meta["extra"] = {"sheets": wb.sheetnames[:20]}
            wb.close()
        elif ext in PREVIEWABLE_CSV_EXTENSIONS:
            with open(file_path, "r", encoding="utf-8", errors="replace", newline="") as fh:
                reader = csv.reader(fh)
                rows = sum(1 for _ in reader)
            meta["row_count"] = rows
            meta["encoding"] = "utf-8"
        elif ext in PREVIEWABLE_TEXT_EXTENSIONS:
            text = file_path.read_text(encoding="utf-8", errors="replace")
            meta["word_count"] = len(text.split())
            meta["row_count"] = text.count("\n") + 1
            meta["encoding"] = "utf-8"
    except Exception as exc:
        logger.debug("Metadata extraction skipped/failed for %s: %s", file_path, exc)
    return meta
