"""URL routing for security APIs."""
from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from security import views

router = DefaultRouter()
router.register("policies", views.SecurityPolicyViewSet, basename="security-policy")
router.register("ip-blocklist", views.IPBlocklistViewSet, basename="ip-blocklist")
router.register("alerts", views.SuspiciousActivityAlertViewSet, basename="security-alert")
router.register("integrity-checks", views.FileIntegrityCheckViewSet, basename="integrity-check")

urlpatterns = [
    path("api/", include(router.urls)),
]
