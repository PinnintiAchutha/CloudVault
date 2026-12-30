"""URL routing for storage analytics."""
from __future__ import annotations

from django.urls import path

from analytics import views

urlpatterns = [
    path("", views.storage_analytics_page, name="storage_analytics"),
    path("api/overview/", views.AnalyticsOverviewAPIView.as_view(), name="api_analytics_overview"),
]
