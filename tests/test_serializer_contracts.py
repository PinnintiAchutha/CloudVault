"""DRF serializer contract and validation tests across all CloudVault modules."""
from __future__ import annotations

import pytest

from audit.models import AuditLog
from audit.serializers import AuditLogSerializer
from authentication.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserSerializer,
)
from backups.models import BackupRecord
from backups.serializers import BackupRecordSerializer
from collaboration.models import Team
from collaboration.serializers import TeamSerializer
from files.models import FileRecord
from files.serializers import FileRecordSerializer
from folders.models import Folder
from folders.serializers import FolderSerializer
from notifications.models import Notification
from notifications.serializers import NotificationSerializer
from recyclebin.models import TrashItem
from recyclebin.serializers import TrashItemSerializer
from sharing.models import FileShare
from sharing.serializers import FileShareSerializer
from users.serializers import UserPreferencesSerializer, UserProfileSerializer


@pytest.mark.django_db
class TestSerializerContracts:
    def test_auth_serializers_validation(self, editor_user):
        assert UserSerializer(editor_user).data["username"] == editor_user.username
        assert RegisterSerializer(
            data={"username": "user1", "email": "u1@x.com", "password": "Password!123"}
        ).is_valid()
        assert not RegisterSerializer(data={"username": "a", "email": "bad", "password": "123"}).is_valid()
        assert LoginSerializer(data={"username": "u1", "password": "p"}).is_valid()
        assert ChangePasswordSerializer(data={"current_password": "a", "new_password": "Password!123"}).is_valid()
        assert PasswordResetRequestSerializer(data={"identifier": "u1"}).is_valid()
        assert PasswordResetConfirmSerializer(data={"token": "abc", "new_password": "Password!123"}).is_valid()

    def test_user_profile_and_preferences_serializers(self, editor_user):
        p_data = UserProfileSerializer(editor_user.profile).data
        assert p_data["username"] == editor_user.username
        pref_ser = UserPreferencesSerializer(
            editor_user.preferences, data={"theme": "dark", "items_per_page": 50}, partial=True
        )
        assert pref_ser.is_valid()

    def test_folder_and_file_serializers(self, editor_user):
        folder = Folder.objects.create(owner=editor_user, name="SerFolder")
        f_data = FolderSerializer(folder).data
        assert f_data["full_path"] == "/SerFolder"
        assert f_data["total_size_bytes"] == 0

        rec = FileRecord.objects.create(
            owner=editor_user,
            folder=folder,
            name="ser.txt",
            extension=".txt",
            file_size=100,
            sha256_checksum="d" * 64,
            storage_path="x",
        )
        r_data = FileRecordSerializer(rec).data
        assert r_data["size_display"] == "100 B"
        assert r_data["owner_username"] == editor_user.username

    def test_sharing_audit_backup_notification_trash_team_serializers(self, editor_user):
        import uuid
        from django.utils import timezone

        rec = FileRecord.objects.create(
            owner=editor_user, name="x.txt", file_size=10, sha256_checksum="e" * 64, storage_path="x"
        )
        share = FileShare.objects.create(file=rec, shared_by=editor_user, share_token="t1")
        assert FileShareSerializer(share).data["is_valid"] is True

        audit = AuditLog.objects.create(category="file", action="file.up", actor_username="ed")
        assert AuditLogSerializer(audit).data["action"] == "file.up"

        bk = BackupRecord.objects.create(name="b1", size_bytes=2048)
        assert BackupRecordSerializer(bk).data["size_display"] == "2.00 KB"

        notif = Notification.objects.create(
            recipient=editor_user, notification_type="system", title="T", message="M"
        )
        assert NotificationSerializer(notif).data["title"] == "T"

        trash = TrashItem.objects.create(
            owner=editor_user,
            item_type="file",
            item_id=uuid.uuid4(),
            item_name="del.txt",
            size_bytes=512,
            scheduled_purge_at=timezone.now(),
        )
        assert TrashItemSerializer(trash).data["size_display"] == "512 B"

        team = Team.objects.create(name="T1", slug="t1", owner=editor_user)
        assert TeamSerializer(team).data["owner_username"] == editor_user.username
