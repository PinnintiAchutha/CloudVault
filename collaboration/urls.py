"""URL routing for team collaboration and document comments."""
from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from collaboration import views

router = DefaultRouter()
router.register("teams", views.TeamViewSet, basename="team")

urlpatterns = [
    path("", views.team_workspace_page, name="team_workspace"),
    path("api/", include(router.urls)),
    path("api/files/<uuid:file_id>/comments/", views.DocumentCommentAPIView.as_view(), name="api_file_comments"),
]
