"""URL routing for advanced search."""
from __future__ import annotations

from django.urls import path

from search import views

urlpatterns = [
    path("", views.search_results_page, name="search_results"),
    path("api/query/", views.SearchAPIView.as_view(), name="api_search_query"),
    path("api/history/", views.SearchHistoryAPIView.as_view(), name="api_search_history"),
    path("api/frequent/", views.FrequentFilesAPIView.as_view(), name="api_search_frequent"),
]
