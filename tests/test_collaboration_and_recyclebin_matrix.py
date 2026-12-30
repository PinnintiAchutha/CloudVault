"""Parametrized collaboration and recycle bin matrix tests."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from collaboration.models import TeamMember
from collaboration.services import CollaborationService
from core.exceptions import PermissionDeniedError
from files.models import FileRecord
from files.services import FileService
from recyclebin.services import RecycleBinService


@pytest.mark.django_db
class TestCollaborationAndRecycleBinMatrix:
    @pytest.mark.parametrize(
        "role,can_invite",
        [
            (TeamMember.ROLE_OWNER, True),
            (TeamMember.ROLE_ADMIN, True),
            (TeamMember.ROLE_MEMBER, False),
            (TeamMember.ROLE_VIEWER, False),
        ],
    )
    def test_team_role_invitation_permissions(self, user_factory, role, can_invite):
        owner = user_factory(username="t_owner")
        actor = user_factory(username="t_actor")
        invitee = user_factory(username="t_invitee")
        team = CollaborationService.create_team(owner=owner, name="SecTeam")
        if role != TeamMember.ROLE_OWNER:
            CollaborationService.invite_member(inviter=owner, team=team, target_user=actor, role=role)
            caller = actor
        else:
            caller = owner

        if can_invite:
            m = CollaborationService.invite_member(inviter=caller, team=team, target_user=invitee)
            assert m.user_id == invitee.id
        else:
            with pytest.raises(PermissionDeniedError):
                CollaborationService.invite_member(inviter=caller, team=team, target_user=invitee)

    @pytest.mark.parametrize("batch_size", [1, 3, 5, 8])
    def test_recycle_bin_bulk_restore_matrix(self, editor_user, batch_size):
        trash_ids = []
        file_ids = []
        for i in range(batch_size):
            f = FileService.upload_file(
                owner=editor_user, uploaded_file=SimpleUploadedFile(f"tr_{i}.txt", b"trash")
            )
            file_ids.append(f.id)
            t = RecycleBinService.soft_delete_file(editor_user, f)
            trash_ids.append(t.id)

        assert FileRecord.objects.filter(id__in=file_ids).count() == 0
        restored = RecycleBinService.bulk_restore(editor_user, trash_ids)
        assert restored == batch_size
        assert FileRecord.objects.filter(id__in=file_ids).count() == batch_size
