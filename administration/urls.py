"""URL routing for enterprise administration."""
from __future__ import annotations

from django.urls import path

from administration import views

urlpatterns = [
    path("", views.admin_dashboard_page, name="admin_dashboard"),
    path("api/overview/", views.AdminOverviewAPIView.as_view(), name="api_admin_overview"),
    path("api/users/<uuid:user_id>/quota/", views.AdminUserQuotaAPIView.as_view(), name="api_admin_user_quota"),
]
