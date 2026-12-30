"""Django AppConfig for analytics."""
from django.apps import AppConfig


class AnalyticsConfig(AppConfig):
    """Configuration for the analytics application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "analytics"
    verbose_name = "Storage Analytics"
