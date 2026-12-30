"""URL routing for Recycle Bin."""
from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from recyclebin import views

router = DefaultRouter()
router.register("items", views.TrashItemViewSet, basename="trash-item")

urlpatterns = [
    path("", views.recycle_bin_page, name="recycle_bin"),
    path("api/", include(router.urls)),
]
