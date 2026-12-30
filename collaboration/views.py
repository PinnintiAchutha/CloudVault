"""Web and DRF API views for team collaboration and document comments."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from collaboration.models import DocumentComment, Team, TeamActivity
from collaboration.serializers import (
    DocumentCommentSerializer,
    TeamActivitySerializer,
    TeamMemberSerializer,
    TeamSerializer,
    WorkspaceSerializer,
)
from collaboration.services import CollaborationService
from core.exceptions import CloudVaultError
from files.models import FileRecord

User = get_user_model()


@login_required
def team_workspace_page(request):
    if request.method == "POST":
        action_type = request.POST.get("action")
        try:
            if action_type == "create_team":
                CollaborationService.create_team(
                    owner=request.user,
                    name=request.POST.get("name", ""),
                    description=request.POST.get("description", ""),
                )
                messages.success(request, "Team created.")
            elif action_type == "invite_member":
                team = get_object_or_404(Team, id=request.POST.get("team_id"))
                target = get_object_or_404(User, username=request.POST.get("username", "").strip())
                CollaborationService.invite_member(
                    inviter=request.user,
                    team=team,
                    target_user=target,
                    role=request.POST.get("role", "member"),
                )
                messages.success(request, f"Added {target.username} to {team.name}.")
            elif action_type == "create_workspace":
                team = get_object_or_404(Team, id=request.POST.get("team_id"))
                CollaborationService.create_workspace(
                    creator=request.user,
                    team=team,
                    name=request.POST.get("name", ""),
                    description=request.POST.get("description", ""),
                )
                messages.success(request, "Workspace created.")
        except CloudVaultError as exc:
            messages.error(request, exc.message)
        return redirect("team_workspace")

    teams = Team.objects.filter(members__user=request.user).distinct().prefetch_related(
        "members__user", "workspaces__root_folder"
    )
    selected_team = teams.first()
    team_id = request.GET.get("team")
    if team_id:
        selected_team = teams.filter(id=team_id).first() or selected_team

    activities = (
        TeamActivity.objects.filter(team=selected_team).select_related("actor")[:20]
        if selected_team
        else []
    )
    storage_report = (
        CollaborationService.team_storage_report(selected_team) if selected_team else None
    )

    return render(
        request,
        "collaboration/workspace.html",
        {
            "teams": teams,
            "selected_team": selected_team,
            "activities": activities,
            "storage_report": storage_report,
        },
    )


class TeamViewSet(viewsets.ModelViewSet):
    serializer_class = TeamSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Team.objects.filter(members__user=self.request.user).distinct()

    def create(self, request, *args, **kwargs):
        team = CollaborationService.create_team(
            owner=request.user,
            name=request.data.get("name", ""),
            description=request.data.get("description", ""),
        )
        return Response(TeamSerializer(team).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def invite(self, request, pk=None):
        team = self.get_object()
        target = get_object_or_404(User, username=request.data.get("username", ""))
        member = CollaborationService.invite_member(
            inviter=request.user,
            team=team,
            target_user=target,
            role=request.data.get("role", "member"),
        )
        return Response(TeamMemberSerializer(member).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def workspaces(self, request, pk=None):
        team = self.get_object()
        ws = CollaborationService.create_workspace(
            creator=request.user,
            team=team,
            name=request.data.get("name", ""),
            description=request.data.get("description", ""),
        )
        return Response(WorkspaceSerializer(ws).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def storage_report(self, request, pk=None):
        team = self.get_object()
        return Response(CollaborationService.team_storage_report(team))

    @action(detail=True, methods=["get"])
    def activity(self, request, pk=None):
        team = self.get_object()
        qs = TeamActivity.objects.filter(team=team).select_related("actor")[:50]
        return Response(TeamActivitySerializer(qs, many=True).data)


class DocumentCommentAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, file_id):
        file_record = get_object_or_404(FileRecord, id=file_id)
        comments = DocumentComment.objects.filter(file=file_record).select_related("author")
        return Response(DocumentCommentSerializer(comments, many=True).data)

    def post(self, request, file_id):
        file_record = get_object_or_404(FileRecord, id=file_id)
        comment = CollaborationService.add_comment(
            request.user,
            file_record,
            request.data.get("content", ""),
            parent_id=request.data.get("parent"),
        )
        return Response(DocumentCommentSerializer(comment).data, status=status.HTTP_201_CREATED)
