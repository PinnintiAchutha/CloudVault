"""URL routing for sharing web pages and APIs."""
from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from sharing import views

router = DefaultRouter()
router.register("files", views.FileShareViewSet, basename="file-share")
router.register("folders", views.FolderShareViewSet, basename="folder-share")

urlpatterns = [
    path("files/", views.shared_files_page, name="shared_files"),
    path("folders/", views.shared_folders_page, name="shared_folders"),
    path("link/<str:token>/", views.share_link_page, name="share_link_page"),
    path("api/", include(router.urls)),
    path("api/link/<str:token>/download/", views.ShareTokenDownloadAPIView.as_view(), name="api_share_download"),
]
