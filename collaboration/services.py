"""Collaboration services: teams, workspaces, member invitations, comments, and team reports."""
from __future__ import annotations

from django.db import transaction
from django.utils.text import slugify

from collaboration.models import DocumentComment, Team, TeamActivity, TeamMember, Workspace
from core.constants import PERM_EDIT, PERM_MANAGE, PERM_READ
from core.exceptions import ConflictError, PermissionDeniedError, ResourceNotFoundError, ValidationError
from core.utils import format_bytes, generate_secure_token
from files.models import FileRecord
from files.services import FileService
from folders.models import Folder, FolderPermission
from folders.services import FolderService


class CollaborationService:
    """Service layer for team workspaces, invitations, comments, and team storage."""

    @staticmethod
    def assert_team_membership(user, team: Team, require_admin: bool = False) -> TeamMember:
        member = TeamMember.objects.filter(team=team, user=user).first()
        if not member and not user.is_superuser:
            raise PermissionDeniedError("You are not a member of this team.")
        if require_admin and member and member.role not in (TeamMember.ROLE_OWNER, TeamMember.ROLE_ADMIN):
            raise PermissionDeniedError("Team administrator permissions are required.")
        return member

    @staticmethod
    @transaction.atomic
    def create_team(*, owner, name: str, description: str = "") -> Team:
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Team name cannot be empty.")
        base_slug = slugify(clean_name) or "team"
        slug = base_slug
        if Team.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{generate_secure_token(3).lower()}"

        team = Team.objects.create(
            name=clean_name,
            slug=slug,
            description=description,
            owner=owner,
        )
        TeamMember.objects.create(team=team, user=owner, role=TeamMember.ROLE_OWNER)
        TeamActivity.objects.create(
            team=team,
            actor=owner,
            action="team.created",
            description=f"Created team '{team.name}'.",
        )
        return team

    @staticmethod
    @transaction.atomic
    def invite_member(*, inviter, team: Team, target_user, role: str = TeamMember.ROLE_MEMBER) -> TeamMember:
        CollaborationService.assert_team_membership(inviter, team, require_admin=True)
        if TeamMember.objects.filter(team=team, user=target_user).exists():
            raise ConflictError(f"User '{target_user.username}' is already a member of '{team.name}'.")

        member = TeamMember.objects.create(
            team=team,
            user=target_user,
            role=role,
            invited_by=inviter,
        )

        # Grant folder permissions on all team workspaces
        perm = PERM_MANAGE if role in (TeamMember.ROLE_OWNER, TeamMember.ROLE_ADMIN) else (
            PERM_READ if role == TeamMember.ROLE_VIEWER else PERM_EDIT
        )
        for ws in team.workspaces.select_related("root_folder").all():
            if ws.root_folder:
                FolderPermission.objects.update_or_create(
                    folder=ws.root_folder,
                    user=target_user,
                    defaults={"permission": perm, "granted_by": inviter},
                )

        TeamActivity.objects.create(
            team=team,
            actor=inviter,
            action="team.member_invited",
            description=f"Invited {target_user.username} as {role}.",
        )
        try:
            from notifications.services import NotificationService

            NotificationService.notify_team_activity(
                target_user, team, f"You were added to team '{team.name}' as {role}."
            )
        except ImportError:
            pass
        return member

    @staticmethod
    @transaction.atomic
    def create_workspace(*, creator, team: Team, name: str, description: str = "") -> Workspace:
        CollaborationService.assert_team_membership(creator, team, require_admin=True)
        root_folder = FolderService.create_folder(
            owner=team.owner,
            name=f"[{team.name}] {name.strip()}",
            description=description,
            is_team_folder=True,
        )
        ws = Workspace.objects.create(
            team=team,
            name=name.strip(),
            description=description,
            root_folder=root_folder,
            created_by=creator,
        )
        # Sync permissions for existing team members
        for m in team.members.select_related("user").all():
            if m.user_id != team.owner_id:
                perm = PERM_READ if m.role == TeamMember.ROLE_VIEWER else PERM_EDIT
                FolderPermission.objects.update_or_create(
                    folder=root_folder,
                    user=m.user,
                    defaults={"permission": perm, "granted_by": creator},
                )

        TeamActivity.objects.create(
            team=team,
            actor=creator,
            action="workspace.created",
            description=f"Created workspace '{ws.name}'.",
        )
        return ws

    @staticmethod
    def add_comment(user, file_record: FileRecord, content: str, parent_id=None) -> DocumentComment:
        FileService.assert_file_access(user, file_record, required=PERM_READ)
        text = (content or "").strip()
        if not text:
            raise ValidationError("Comment cannot be empty.")
        parent = None
        if parent_id:
            parent = DocumentComment.objects.filter(id=parent_id, file=file_record).first()
            if not parent:
                raise ResourceNotFoundError("Parent comment not found.")
        return DocumentComment.objects.create(
            file=file_record,
            author=user,
            content=text,
            parent=parent,
        )

    @staticmethod
    def team_storage_report(team: Team) -> dict:
        total_bytes = 0
        workspace_breakdown = []
        for ws in team.workspaces.select_related("root_folder").all():
            ws_bytes = FolderService.calculate_folder_size(ws.root_folder) if ws.root_folder else 0
            total_bytes += ws_bytes
            workspace_breakdown.append({
                "workspace_id": str(ws.id),
                "name": ws.name,
                "size_bytes": ws_bytes,
                "size_display": format_bytes(ws_bytes),
            })
        return {
            "team_id": str(team.id),
            "team_name": team.name,
            "member_count": team.members.count(),
            "workspace_count": len(workspace_breakdown),
            "total_bytes": total_bytes,
            "total_display": format_bytes(total_bytes),
            "quota_bytes": team.storage_quota_bytes,
            "quota_display": format_bytes(team.storage_quota_bytes),
            "workspaces": workspace_breakdown,
        }
