"""Internal notification center service."""
from __future__ import annotations

from django.utils import timezone

from notifications.models import Notification


class NotificationService:
    """Creates and manages internal user notifications."""

    @staticmethod
    def create_notification(
        *,
        recipient,
        notification_type: str,
        title: str,
        message: str,
        action_url: str = "",
    ) -> Notification:
        return Notification.objects.create(
            recipient=recipient,
            notification_type=notification_type,
            title=title[:200],
            message=message[:1000],
            action_url=action_url[:255],
        )

    @staticmethod
    def notify_file_uploaded(user, file_record) -> Notification | None:
        prefs = getattr(user, "preferences", None)
        if prefs and not prefs.notify_on_upload:
            return None
        return NotificationService.create_notification(
            recipient=user,
            notification_type=Notification.TYPE_UPLOAD,
            title="File uploaded",
            message=f"'{file_record.name}' ({file_record.size_display}) was uploaded.",
            action_url=f"/previews/{file_record.id}/",
        )

    @staticmethod
    def notify_file_shared(sender, recipient, file_record, permission: str) -> Notification | None:
        prefs = getattr(recipient, "preferences", None)
        if prefs and not prefs.notify_on_share:
            return None
        return NotificationService.create_notification(
            recipient=recipient,
            notification_type=Notification.TYPE_SHARE,
            title="File shared with you",
            message=f"{sender.username} shared '{file_record.name}' with you ({permission} access).",
            action_url="/sharing/files/",
        )

    @staticmethod
    def notify_quota_warning(user, usage_percent: float, message: str) -> Notification | None:
        prefs = getattr(user, "preferences", None)
        if prefs and not prefs.notify_on_quota_warning:
            return None
        return NotificationService.create_notification(
            recipient=user,
            notification_type=Notification.TYPE_QUOTA,
            title=f"Storage quota at {usage_percent:.1f}%",
            message=message,
            action_url="/analytics/",
        )

    @staticmethod
    def notify_share_expiring(user, file_name: str) -> Notification:
        return NotificationService.create_notification(
            recipient=user,
            notification_type=Notification.TYPE_EXPIRATION,
            title="Share link expiring soon",
            message=f"Your share link for '{file_name}' is expiring soon.",
            action_url="/sharing/files/",
        )

    @staticmethod
    def notify_team_activity(user, team, message: str) -> Notification:
        return NotificationService.create_notification(
            recipient=user,
            notification_type=Notification.TYPE_TEAM,
            title=f"Team: {team.name}",
            message=message,
            action_url="/collaboration/",
        )

    @staticmethod
    def mark_as_read(user, notification_id) -> int:
        return Notification.objects.filter(
            id=notification_id, recipient=user, is_read=False
        ).update(is_read=True, read_at=timezone.now())

    @staticmethod
    def mark_all_read(user) -> int:
        return Notification.objects.filter(recipient=user, is_read=False).update(
            is_read=True, read_at=timezone.now()
        )
