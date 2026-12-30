"""URL routing for files web and API endpoints."""
from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from files import views

router = DefaultRouter()
router.register("items", views.FileViewSet, basename="file")

urlpatterns = [
    path("", views.my_files_page, name="my_files"),
    path("recent/", views.recent_files_page, name="recent_files"),
    path("favorites/", views.favorites_page, name="favorites"),
    path("api/", include(router.urls)),
]
