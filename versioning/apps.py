"""Django AppConfig for versioning."""
from django.apps import AppConfig


class VersioningConfig(AppConfig):
    """Configuration for the versioning application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "versioning"
    verbose_name = "File Version Control"
