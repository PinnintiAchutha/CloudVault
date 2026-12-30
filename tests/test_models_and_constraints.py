"""Model constraints, properties, string representations, and manager tests."""
from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from django.db import IntegrityError as DjangoIntegrityError
from django.utils import timezone

from audit.models import AuditLog, DownloadHistory, LoginHistory, UploadHistory
from authentication.models import LocalPasswordResetToken, UserSession
from backups.models import BackupRecord, BackupSchedule, RestoreRecord
from collaboration.models import DocumentComment, Team, TeamActivity, TeamMember, Workspace
from files.models import Favorite, FileMetadata, FilePermission, FileRecord, FileTag
from folders.models import Folder, FolderPermission, StarredFolder
from notifications.models import Notification
from recyclebin.models import TrashItem, TrashRetentionPolicy
from search.models import SearchHistory, SearchIndex
from security.models import (
    FileIntegrityCheck,
    IPBlocklist,
    SecurityPolicy,
    SuspiciousActivityAlert,
)
from sharing.models import FileShare, FolderShare, ShareAccessLog
from storage.models import StorageAlert, StorageQuota, StorageUsage
from users.models import UserActivity, UserPreferences, UserProfile


@pytest.mark.django_db
class TestModelsAndConstraints:
    def test_user_and_session_properties(self, editor_user):
        assert editor_user.username in str(editor_user)
        assert editor_user.full_name == editor_user.username
        assert editor_user.is_admin_role is False
        assert editor_user.is_locked is False

        sess = UserSession.objects.create(user=editor_user, session_key="k1")
        assert "active=True" in str(sess)
        sess.revoke()
        assert sess.is_active is False

        tok = LocalPasswordResetToken.objects.create(
            user=editor_user,
            token="tok-123",
            expires_at=timezone.now() + timedelta(hours=1),
        )
        assert tok.is_valid is True
        tok.mark_used()
        assert tok.is_valid is False

    def test_folder_soft_delete_and_unique_constraint(self, editor_user):
        parent = Folder.objects.create(owner=editor_user, name="Parent")
        f1 = Folder.objects.create(owner=editor_user, parent=parent, name="Docs")
        assert str(f1) == "Docs"
        with pytest.raises(DjangoIntegrityError):
            Folder.objects.create(owner=editor_user, parent=parent, name="Docs")

    def test_soft_deleted_folder_allows_recreating_same_name(self, editor_user):
        f1 = Folder.objects.create(owner=editor_user, name="Reusable")
        f1.soft_delete()
        f2 = Folder.objects.create(owner=editor_user, name="Reusable")
        assert f2.id != f1.id
        assert Folder.objects.filter(name="Reusable").count() == 1
        assert Folder.all_objects.filter(name="Reusable").count() == 2

    def test_file_record_and_related_models_str(self, editor_user):
        rec = FileRecord.objects.create(
            owner=editor_user,
            name="test.pdf",
            extension=".pdf",
            file_size=2048,
            sha256_checksum="a" * 64,
            storage_path="users/1/aa/test.pdf",
        )
        assert "test.pdf" in str(rec)
        assert rec.size_display == "2.00 KB"

        meta = FileMetadata.objects.create(file=rec, page_count=3)
        assert "test.pdf" in str(meta)

        perm = FilePermission.objects.create(file=rec, user=editor_user, permission="read")
        assert "test.pdf" in str(perm)

        tag = FileTag.objects.create(file=rec, name="urgent")
        assert str(tag) == "#urgent"

        fav = Favorite.objects.create(user=editor_user, file=rec)
        assert "Favorite" in str(fav)

    def test_storage_models_properties(self, editor_user):
        q = StorageQuota.objects.create(user=editor_user, quota_bytes=1024 * 1024)
        assert "1.00 MB" in str(q)
        u = StorageUsage.objects.create(
            user=editor_user, active_bytes=100, trash_bytes=50, versions_bytes=25
        )
        assert u.total_bytes == 175
        assert "175 B" in str(u)
        a = StorageAlert.objects.create(user=editor_user, message="Warn", usage_percent=85.0)
        assert a.is_acknowledged is False

    def test_sharing_models_validity_flags(self, editor_user):
        rec = FileRecord.objects.create(
            owner=editor_user,
            name="s.txt",
            file_size=10,
            sha256_checksum="b" * 64,
            storage_path="x",
        )
        s = FileShare.objects.create(
            file=rec,
            shared_by=editor_user,
            share_token="tok-abc",
            max_downloads=1,
            download_count=1,
        )
        assert s.is_valid is False
        assert "Share(" in str(s)

        folder = Folder.objects.create(owner=editor_user, name="SF")
        fs = FolderShare.objects.create(
            folder=folder,
            shared_by=editor_user,
            share_token="ftok-1",
            expires_at=timezone.now() - timedelta(minutes=1),
        )
        assert fs.is_expired is True
        assert fs.is_valid is False

    def test_security_audit_and_backup_models_str(self, editor_user):
        sp = SecurityPolicy.objects.create(name="Default")
        assert "Default" in str(sp)
        ip = IPBlocklist.objects.create(ip_address="192.0.2.1", reason="Test")
        assert "192.0.2.1" in str(ip)
        al = SuspiciousActivityAlert.objects.create(event_type="x", severity="high", description="d")
        assert "[HIGH]" in str(al)
        ic = FileIntegrityCheck.objects.create(
            file_id=uuid.uuid4(), filename="f.txt", expected_sha256="c" * 64, status="passed"
        )
        assert "passed" in str(ic)
        au = AuditLog.objects.create(category="file", action="file.test", actor_username="ed")
        assert "file.test" in str(au)
        br = BackupRecord.objects.create(name="bk1", size_bytes=1024)
        assert "bk1" in str(br)
        assert br.size_display == "1.00 KB"

    def test_recyclebin_collaboration_search_notifications_str(self, editor_user):
        tp = TrashRetentionPolicy.objects.create(name="30d", retention_days=30)
        assert "30 days" in str(tp)
        ti = TrashItem.objects.create(
            owner=editor_user,
            item_type="file",
            item_id=uuid.uuid4(),
            item_name="old.txt",
            scheduled_purge_at=timezone.now() + timedelta(days=5),
        )
        assert ti.is_in_trash is True
        assert ti.is_ready_for_purge is False

        team = Team.objects.create(name="Ops", slug="ops", owner=editor_user)
        tm = TeamMember.objects.create(team=team, user=editor_user, role="owner")
        ws = Workspace.objects.create(team=team, name="Main")
        assert "Ops" in str(tm)
        assert "Main" in str(ws)

        n = Notification.objects.create(
            recipient=editor_user, notification_type="system", title="Hi", message="Msg"
        )
        assert "Hi" in str(n)

        sh = SearchHistory.objects.create(user=editor_user, query="test", result_count=2)
        assert "test" in str(sh)
