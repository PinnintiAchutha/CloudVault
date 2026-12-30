"""Django AppConfig for users."""
from django.apps import AppConfig


class UsersConfig(AppConfig):
    """Configuration for the users application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "users"
    verbose_name = "User Profiles & Activity"

    def ready(self) -> None:
        import users.signals  # noqa: F401
