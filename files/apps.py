"""Django AppConfig for files."""
from django.apps import AppConfig


class FilesConfig(AppConfig):
    """Configuration for the files application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "files"
    verbose_name = "File Management"
