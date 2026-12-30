"""Collaboration models: Team, TeamMember, Workspace, DocumentComment, TeamActivity."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from core.models import TimeStampedModel
from files.models import FileRecord
from folders.models import Folder


class Team(TimeStampedModel):
    """Enterprise team for collaborative document management."""

    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField(blank=True, max_length=1000)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_teams",
    )
    storage_quota_bytes = models.BigIntegerField(default=20 * 1024 * 1024 * 1024)

    class Meta:
        db_table = "cv_teams"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class TeamMember(TimeStampedModel):
    """Membership and role inside a Team."""

    ROLE_OWNER = "owner"
    ROLE_ADMIN = "admin"
    ROLE_MEMBER = "member"
    ROLE_VIEWER = "viewer"

    ROLE_CHOICES = [
        (ROLE_OWNER, "Owner"),
        (ROLE_ADMIN, "Team Admin"),
        (ROLE_MEMBER, "Member"),
        (ROLE_VIEWER, "Viewer"),
    ]

    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="team_memberships",
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_MEMBER)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_team_invitations",
    )

    class Meta:
        db_table = "cv_team_members"
        unique_together = ("team", "user")

    def __str__(self) -> str:
        return f"{self.user.username} in {self.team.name} ({self.role})"


class Workspace(TimeStampedModel):
    """Collaborative workspace linked to a Team and a root team Folder."""

    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="workspaces")
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, max_length=1000)
    root_folder = models.OneToOneField(
        Folder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="workspace",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )

    class Meta:
        db_table = "cv_workspaces"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.team.name} / {self.name}"


class DocumentComment(TimeStampedModel):
    """Threaded comments on a FileRecord."""

    file = models.ForeignKey(FileRecord, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="document_comments",
    )
    content = models.TextField(max_length=2000)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="replies",
    )
    is_resolved = models.BooleanField(default=False)

    class Meta:
        db_table = "cv_document_comments"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"Comment by {self.author.username} on {self.file.name}"


class TeamActivity(TimeStampedModel):
    """Activity feed for a Team."""

    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="activities")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )
    action = models.CharField(max_length=100)
    description = models.CharField(max_length=500)

    class Meta:
        db_table = "cv_team_activities"
        ordering = ["-created_at"]
