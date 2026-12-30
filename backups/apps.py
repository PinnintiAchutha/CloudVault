"""Django AppConfig for backups."""
from django.apps import AppConfig


class BackupsConfig(AppConfig):
    """Configuration for the backups application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "backups"
    verbose_name = "Backup & Recovery"
