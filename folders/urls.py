"""URL routing for folders web and API endpoints."""
from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from folders import views

router = DefaultRouter()
router.register("items", views.FolderViewSet, basename="folder")

urlpatterns = [
    path("", views.my_folders_page, name="my_folders"),
    path("api/", include(router.urls)),
]
