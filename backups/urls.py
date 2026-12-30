"""URL routing for backup and recovery."""
from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from backups import views

router = DefaultRouter()
router.register("records", views.BackupRecordViewSet, basename="backup-record")
router.register("schedules", views.BackupScheduleViewSet, basename="backup-schedule")

urlpatterns = [
    path("", views.backup_management_page, name="backup_management"),
    path("api/", include(router.urls)),
]
