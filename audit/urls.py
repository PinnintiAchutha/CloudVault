"""URL routing for audit logs and compliance APIs."""
from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from audit import views

router = DefaultRouter()
router.register("logs", views.AuditLogViewSet, basename="audit-log")
router.register("downloads", views.DownloadHistoryViewSet, basename="download-history")
router.register("uploads", views.UploadHistoryViewSet, basename="upload-history")
router.register("logins", views.LoginHistoryViewSet, basename="login-history")

urlpatterns = [
    path("", views.audit_logs_page, name="audit_logs"),
    path("api/", include(router.urls)),
]
