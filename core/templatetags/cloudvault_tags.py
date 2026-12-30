"""Custom Django template tags and filters for CloudVault UI."""
from __future__ import annotations

from django import template

from core.utils import format_bytes

register = template.Library()

_CATEGORY_ICONS = {
    "documents": "bi-file-earmark-text text-primary",
    "spreadsheets": "bi-file-earmark-spreadsheet text-success",
    "presentations": "bi-file-earmark-slides text-warning",
    "images": "bi-file-earmark-image text-info",
    "archives": "bi-file-earmark-zip text-secondary",
    "code": "bi-file-earmark-code text-dark",
    "audio": "bi-file-earmark-music text-danger",
    "video": "bi-file-earmark-play text-danger",
}


@register.filter
def human_bytes(value) -> str:
    """Format an integer byte count into a human-readable string."""
    try:
        return format_bytes(int(value or 0))
    except (TypeError, ValueError):
        return "0 B"


@register.filter
def category_icon(category: str) -> str:
    """Return Bootstrap Icon CSS classes for a CloudVault file category."""
    return _CATEGORY_ICONS.get((category or "").lower(), "bi-file-earmark text-muted")


@register.filter
def percentage(part, whole) -> float:
    """Compute safe percentage for progress bars."""
    try:
        w = float(whole)
        if w <= 0:
            return 0.0
        return round(min(100.0, (float(part) / w) * 100.0), 1)
    except (TypeError, ValueError, ZeroDivisionError):
        return 0.0
