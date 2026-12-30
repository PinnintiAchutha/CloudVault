"""Django AppConfig for recyclebin."""
from django.apps import AppConfig


class RecyclebinConfig(AppConfig):
    """Configuration for the recyclebin application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "recyclebin"
    verbose_name = "Recycle Bin & Retention"
