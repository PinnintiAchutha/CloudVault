"""URL routing for document previews."""
from __future__ import annotations

from django.urls import path

from previews import views

urlpatterns = [
    path("<uuid:file_id>/", views.file_preview_page, name="file_preview"),
    path("api/<uuid:file_id>/", views.FilePreviewAPIView.as_view(), name="api_file_preview"),
]
