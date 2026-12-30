"""URL routing for storage APIs."""
from __future__ import annotations

from django.urls import path

from storage import views

urlpatterns = [
    path("api/summary/", views.StorageSummaryAPIView.as_view(), name="api_storage_summary"),
    path("api/by-category/", views.StorageByCategoryAPIView.as_view(), name="api_storage_by_category"),
    path("api/duplicates/", views.DuplicateFilesAPIView.as_view(), name="api_storage_duplicates"),
    path("api/large-files/", views.LargeFilesAPIView.as_view(), name="api_storage_large_files"),
    path("api/optimization/", views.OptimizationReportAPIView.as_view(), name="api_storage_optimization"),
    path("api/alerts/", views.StorageAlertsAPIView.as_view(), name="api_storage_alerts"),
]
