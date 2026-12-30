"""Django AppConfig for search."""
from django.apps import AppConfig


class SearchConfig(AppConfig):
    """Configuration for the search application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "search"
    verbose_name = "Advanced Search & Indexing"
