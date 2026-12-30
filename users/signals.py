"""Signals for automatically provisioning user profile and preferences."""
from __future__ import annotations

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from users.models import UserPreferences, UserProfile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile_and_preferences(sender, instance, created: bool, **kwargs) -> None:
    """Create UserProfile and UserPreferences whenever a new User is saved."""
    if created:
        UserProfile.objects.get_or_create(user=instance)
        UserPreferences.objects.get_or_create(user=instance)
