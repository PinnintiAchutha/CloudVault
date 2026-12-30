"""Tests for internal NotificationService and NotificationViewSet."""
from __future__ import annotations

import pytest

from notifications.models import Notification
from notifications.services import NotificationService


@pytest.mark.django_db
class TestNotificationService:
    def test_create_and_mark_read(self, auth_api_client, editor_user):
        n1 = NotificationService.create_notification(
            recipient=editor_user,
            notification_type=Notification.TYPE_SYSTEM,
            title="Welcome",
            message="Welcome to CloudVault.",
        )
        assert Notification.objects.filter(recipient=editor_user, is_read=False).count() == 1

        uc = auth_api_client.get("/notifications/api/items/unread_count/")
        assert uc.status_code == 200
        assert uc.data["unread_count"] == 1

        mr = auth_api_client.post(f"/notifications/api/items/{n1.id}/mark_read/")
        assert mr.status_code == 200
        n1.refresh_from_db()
        assert n1.is_read is True

        NotificationService.notify_share_expiring(editor_user, "contract.pdf")
        ma = auth_api_client.post("/notifications/api/items/mark_all_read/")
        assert ma.status_code == 200
        assert Notification.objects.filter(recipient=editor_user, is_read=False).count() == 0
