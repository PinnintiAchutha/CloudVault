"""Local text and metadata diff engine for FileVersion comparison."""

from __future__ import annotations

import difflib
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from core.exceptions import ValidationError


TEXT_DIFF_EXTENSIONS = {
    ".txt",
    ".md",
    ".csv",
    ".json",
    ".xml",
    ".yaml",
    ".yml",
    ".py",
    ".js",
    ".css",
    ".html",
    ".log",
    ".ini",
    ".conf",
}


@dataclass
class VersionDiffResult:
    """Structured diff output comparing two file versions."""

    from_version: int
    to_version: int
    is_text: bool
    identical_content: bool
    added_lines: int
    removed_lines: int
    unified_diff: List[str]
    metadata_changes: Dict[str, Dict[str, object]]


class VersionDiffEngine:
    """Computes unified diffs and metadata deltas between two FileVersion instances."""

    MAX_DIFF_BYTES = 2 * 1024 * 1024  # 2 MB cap for in-memory text diffing

    @classmethod
    def compare_versions(cls, version_a, version_b) -> VersionDiffResult:
        """Compare two FileVersion instances belonging to the same FileRecord."""
        if version_a.file_id != version_b.file_id:
            raise ValidationError("Versions must belong to the same file.")

        identical = version_a.sha256_checksum == version_b.sha256_checksum
        meta_changes: Dict[str, Dict[str, object]] = {}
        if version_a.file_size != version_b.file_size:
            meta_changes["file_size"] = {
                "from": version_a.file_size,
                "to": version_b.file_size,
            }
        if version_a.sha256_checksum != version_b.sha256_checksum:
            meta_changes["sha256_checksum"] = {
                "from": version_a.sha256_checksum,
                "to": version_b.sha256_checksum,
            }

        ext = Path(version_a.file.name).suffix.lower()
        is_text = ext in TEXT_DIFF_EXTENSIONS
        if identical or not is_text:
            return VersionDiffResult(
                from_version=version_a.version_number,
                to_version=version_b.version_number,
                is_text=is_text,
                identical_content=identical,
                added_lines=0,
                removed_lines=0,
                unified_diff=[],
                metadata_changes=meta_changes,
            )

        if version_a.file_size > cls.MAX_DIFF_BYTES or version_b.file_size > cls.MAX_DIFF_BYTES:
            return VersionDiffResult(
                from_version=version_a.version_number,
                to_version=version_b.version_number,
                is_text=False,
                identical_content=False,
                added_lines=0,
                removed_lines=0,
                unified_diff=[],
                metadata_changes=meta_changes,
            )

        from files.storage_engine import LocalStorageEngine

        engine = LocalStorageEngine()
        lines_a = engine.resolve_path(version_a.storage_path).read_bytes().decode("utf-8", errors="replace").splitlines()
        lines_b = engine.resolve_path(version_b.storage_path).read_bytes().decode("utf-8", errors="replace").splitlines()

        diff_lines = list(
            difflib.unified_diff(
                lines_a,
                lines_b,
                fromfile=f"v{version_a.version_number}",
                tofile=f"v{version_b.version_number}",
                lineterm="",
            )
        )
        added = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
        removed = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))

        return VersionDiffResult(
            from_version=version_a.version_number,
            to_version=version_b.version_number,
            is_text=True,
            identical_content=False,
            added_lines=added,
            removed_lines=removed,
            unified_diff=diff_lines,
            metadata_changes=meta_changes,
        )
