"""Django AppConfig for sharing."""
from django.apps import AppConfig


class SharingConfig(AppConfig):
    """Configuration for the sharing application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "sharing"
    verbose_name = "File & Folder Sharing"
