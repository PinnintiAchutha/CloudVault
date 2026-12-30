"""DRF serializers for teams, workspaces, members, comments, and activity."""
from __future__ import annotations

from rest_framework import serializers

from collaboration.models import DocumentComment, Team, TeamActivity, TeamMember, Workspace


class TeamMemberSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = TeamMember
        fields = ["id", "user", "username", "email", "role", "created_at"]


class WorkspaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Workspace
        fields = ["id", "team", "name", "description", "root_folder", "created_at"]


class TeamSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source="owner.username", read_only=True)
    members = TeamMemberSerializer(many=True, read_only=True)
    workspaces = WorkspaceSerializer(many=True, read_only=True)

    class Meta:
        model = Team
        fields = ["id", "name", "slug", "description", "owner_username", "members", "workspaces", "created_at"]


class DocumentCommentSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source="author.username", read_only=True)

    class Meta:
        model = DocumentComment
        fields = ["id", "file", "author_username", "content", "parent", "is_resolved", "created_at"]


class TeamActivitySerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", read_only=True, default="system")

    class Meta:
        model = TeamActivity
        fields = ["id", "actor_username", "action", "description", "created_at"]
