"""URL routing for file version control."""
from __future__ import annotations

from django.urls import path

from versioning import views

urlpatterns = [
    path("<uuid:file_id>/", views.version_history_page, name="file_version_history"),
    path("api/<uuid:file_id>/", views.FileVersionListUploadAPIView.as_view(), name="api_file_versions"),
    path("api/<uuid:file_id>/compare/", views.FileVersionCompareAPIView.as_view(), name="api_file_version_compare"),
    path("api/<uuid:file_id>/<int:version_number>/restore/", views.FileVersionRestoreAPIView.as_view(), name="api_file_version_restore"),
    path("api/<uuid:file_id>/<int:version_number>/download/", views.FileVersionDownloadAPIView.as_view(), name="api_file_version_download"),
]
