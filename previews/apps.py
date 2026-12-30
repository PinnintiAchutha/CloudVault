"""Django AppConfig for previews."""
from django.apps import AppConfig


class PreviewsConfig(AppConfig):
    """Configuration for the previews application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "previews"
    verbose_name = "Document Previews"
