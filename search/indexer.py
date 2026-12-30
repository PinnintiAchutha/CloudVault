"""Local document text extractor and FTS indexer (zero external APIs)."""
from __future__ import annotations

import logging
from pathlib import Path

from django.db import connection

from core.constants import (
    PREVIEWABLE_CSV_EXTENSIONS,
    PREVIEWABLE_DOCX_EXTENSIONS,
    PREVIEWABLE_PDF_EXTENSIONS,
    PREVIEWABLE_TEXT_EXTENSIONS,
    PREVIEWABLE_XLSX_EXTENSIONS,
)
from files.models import FileRecord
from files.storage_engine import storage_engine
from search.models import SearchIndex

logger = logging.getLogger("cloudvault")
MAX_INDEXED_CHARS = 100_000


def extract_searchable_text(file_path: Path, extension: str) -> str:
    """Extract plain text from supported document formats locally."""
    ext = extension.lower()
    try:
        if ext in PREVIEWABLE_TEXT_EXTENSIONS or ext in PREVIEWABLE_CSV_EXTENSIONS:
            return file_path.read_text(encoding="utf-8", errors="replace")[:MAX_INDEXED_CHARS]
        if ext in PREVIEWABLE_PDF_EXTENSIONS:
            import fitz

            chunks = []
            with fitz.open(str(file_path)) as doc:
                for page in doc[:50]:
                    chunks.append(page.get_text("text"))
                    if sum(len(c) for c in chunks) >= MAX_INDEXED_CHARS:
                        break
            return "\n".join(chunks)[:MAX_INDEXED_CHARS]
        if ext in PREVIEWABLE_DOCX_EXTENSIONS:
            import docx

            doc = docx.Document(str(file_path))
            return "\n".join(p.text for p in doc.paragraphs)[:MAX_INDEXED_CHARS]
        if ext in PREVIEWABLE_XLSX_EXTENSIONS:
            import openpyxl

            wb = openpyxl.load_workbook(str(file_path), read_only=True, data_only=True)
            parts = []
            for sheet_name in wb.sheetnames[:10]:
                ws = wb[sheet_name]
                for row in ws.iter_rows(max_row=200, values_only=True):
                    vals = [str(v) for v in row if v is not None]
                    if vals:
                        parts.append(" ".join(vals))
            wb.close()
            return "\n".join(parts)[:MAX_INDEXED_CHARS]
    except Exception as exc:
        logger.debug("Text extraction skipped for %s: %s", file_path, exc)
    return ""


class SearchIndexer:
    """Maintains local SearchIndex records and optional SQLite FTS5 virtual table."""

    @staticmethod
    def ensure_sqlite_fts_table() -> None:
        if connection.vendor != "sqlite":
            return
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS cv_files_fts USING fts5(
                    file_id UNINDEXED,
                    filename,
                    content
                );
                """
            )

    @staticmethod
    def index_file(file_record: FileRecord) -> SearchIndex:
        disk_path = storage_engine.resolve_path(file_record.storage_path)
        text = ""
        if disk_path.exists():
            text = extract_searchable_text(disk_path, file_record.extension)

        idx_obj, _ = SearchIndex.objects.update_or_create(
            file=file_record,
            defaults={
                "filename_tokens": file_record.name,
                "extracted_text": text,
            },
        )

        if connection.vendor == "sqlite":
            try:
                SearchIndexer.ensure_sqlite_fts_table()
                with connection.cursor() as cursor:
                    cursor.execute("DELETE FROM cv_files_fts WHERE file_id = ?", [str(file_record.id)])
                    cursor.execute(
                        "INSERT INTO cv_files_fts (file_id, filename, content) VALUES (?, ?, ?)",
                        [str(file_record.id), file_record.name, text],
                    )
            except Exception as exc:
                logger.debug("SQLite FTS5 update skipped: %s", exc)

        return idx_obj

    @staticmethod
    def rebuild_all_indexes() -> int:
        count = 0
        for f in FileRecord.objects.all().iterator():
            SearchIndexer.index_file(f)
            count += 1
        return count
