"""URL routing for notifications."""
from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from notifications import views

router = DefaultRouter()
router.register("items", views.NotificationViewSet, basename="notification")

urlpatterns = [
    path("", views.notifications_page, name="notifications_center"),
    path("api/", include(router.urls)),
]
