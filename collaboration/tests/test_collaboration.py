"""Tests for CollaborationService: teams, invitations, workspaces, comments, and reports."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from collaboration.models import DocumentComment, TeamMember
from collaboration.services import CollaborationService
from files.services import FileService
from folders.services import FolderService


@pytest.mark.django_db
class TestCollaborationService:
    def test_team_workspace_invitation_and_storage_report(self, editor_user, second_user):
        team = CollaborationService.create_team(owner=editor_user, name="Platform Engineering")
        ws = CollaborationService.create_workspace(creator=editor_user, team=team, name="Docs")
        CollaborationService.invite_member(
            inviter=editor_user, team=team, target_user=second_user, role=TeamMember.ROLE_MEMBER
        )
        FileService.upload_file(
            owner=editor_user,
            uploaded_file=SimpleUploadedFile("arch.txt", b"architecture"),
            folder=ws.root_folder,
        )
        FolderService.assert_folder_access(second_user, ws.root_folder, required="edit")
        report = CollaborationService.team_storage_report(team)
        assert report["member_count"] == 2
        assert report["total_bytes"] == 12

    def test_document_comments_and_api(self, auth_api_client, editor_user, sample_text_file):
        rec = FileService.upload_file(owner=editor_user, uploaded_file=sample_text_file)
        c = CollaborationService.add_comment(editor_user, rec, "Looks good to me!")
        assert DocumentComment.objects.filter(id=c.id).exists()

        resp = auth_api_client.get(f"/collaboration/api/files/{rec.id}/comments/")
        assert resp.status_code == 200
        assert len(resp.data) == 1
