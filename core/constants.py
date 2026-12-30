"""Shared constants for CloudVault."""
from __future__ import annotations

# Dangerous extensions blocked from upload by default
BLOCKED_EXTENSIONS: frozenset[str] = frozenset({
    ".exe", ".bat", ".cmd", ".com", ".msi", ".scr", ".pif",
    ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh", ".ps1",
    ".sh", ".bash", ".dll", ".sys", ".drv", ".cpl", ".hta",
})

# Supported document preview categories
PREVIEWABLE_IMAGE_EXTENSIONS: frozenset[str] = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg", ".ico",
})

PREVIEWABLE_TEXT_EXTENSIONS: frozenset[str] = frozenset({
    ".txt", ".md", ".log", ".json", ".xml", ".yaml", ".yml",
    ".ini", ".cfg", ".py", ".js", ".ts", ".html", ".css", ".sql",
})

PREVIEWABLE_CSV_EXTENSIONS: frozenset[str] = frozenset({".csv", ".tsv"})
PREVIEWABLE_PDF_EXTENSIONS: frozenset[str] = frozenset({".pdf"})
PREVIEWABLE_DOCX_EXTENSIONS: frozenset[str] = frozenset({".docx"})
PREVIEWABLE_XLSX_EXTENSIONS: frozenset[str] = frozenset({".xlsx", ".xlsm"})

ALL_PREVIEWABLE_EXTENSIONS: frozenset[str] = (
    PREVIEWABLE_IMAGE_EXTENSIONS
    | PREVIEWABLE_TEXT_EXTENSIONS
    | PREVIEWABLE_CSV_EXTENSIONS
    | PREVIEWABLE_PDF_EXTENSIONS
    | PREVIEWABLE_DOCX_EXTENSIONS
    | PREVIEWABLE_XLSX_EXTENSIONS
)

# File category mapping for storage analytics
FILE_CATEGORIES: dict[str, frozenset[str]] = {
    "documents": frozenset({".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md"}),
    "spreadsheets": frozenset({".xls", ".xlsx", ".xlsm", ".csv", ".tsv", ".ods"}),
    "presentations": frozenset({".ppt", ".pptx", ".odp"}),
    "images": PREVIEWABLE_IMAGE_EXTENSIONS,
    "archives": frozenset({".zip", ".tar", ".gz", ".bz2", ".7z", ".rar"}),
    "code": frozenset({".py", ".js", ".ts", ".html", ".css", ".json", ".xml", ".yaml", ".yml", ".sql"}),
    "audio": frozenset({".mp3", ".wav", ".ogg", ".flac", ".aac", ".m4a"}),
    "video": frozenset({".mp4", ".webm", ".mkv", ".avi", ".mov"}),
}

# User roles
ROLE_ADMIN = "admin"
ROLE_MANAGER = "manager"
ROLE_EDITOR = "editor"
ROLE_VIEWER = "viewer"
ROLE_AUDITOR = "auditor"

USER_ROLES = [
    (ROLE_ADMIN, "Administrator"),
    (ROLE_MANAGER, "Manager"),
    (ROLE_EDITOR, "Editor"),
    (ROLE_VIEWER, "Viewer"),
    (ROLE_AUDITOR, "Auditor"),
]

# Permission levels
PERM_READ = "read"
PERM_DOWNLOAD = "download"
PERM_EDIT = "edit"
PERM_MANAGE = "manage"

PERMISSION_CHOICES = [
    (PERM_READ, "Read Only"),
    (PERM_DOWNLOAD, "Read & Download"),
    (PERM_EDIT, "Read, Download & Edit"),
    (PERM_MANAGE, "Full Management"),
]
