"""Web and DRF API views for enterprise administration."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework.response import Response
from rest_framework.views import APIView

from administration.services import AdminDashboardService
from audit.models import AuditLog
from authentication.permissions import role_required
from core.constants import ROLE_ADMIN, USER_ROLES
from core.permissions import IsAdminUserRole
from security.models import SuspiciousActivityAlert

User = get_user_model()


@login_required
@role_required(ROLE_ADMIN)
def admin_dashboard_page(request):
    if request.method == "POST":
        action_type = request.POST.get("action")
        target_user = get_object_or_404(User, id=request.POST.get("user_id"))
        if action_type == "update_quota":
            gb = int(request.POST.get("quota_gb", 5))
            AdminDashboardService.update_user_quota(request.user, target_user, gb * 1024 * 1024 * 1024)
            messages.success(request, f"Updated quota for {target_user.username} to {gb} GB.")
        elif action_type == "toggle_active":
            AdminDashboardService.set_user_active_status(request.user, target_user, not target_user.is_active)
            messages.info(request, f"Updated status for {target_user.username}.")
        elif action_type == "update_role":
            AdminDashboardService.set_user_role(request.user, target_user, request.POST.get("role", "editor"))
            messages.success(request, f"Updated role for {target_user.username}.")
        return redirect("admin_dashboard")

    overview = AdminDashboardService.get_system_overview()
    users = User.objects.select_related("storage_quota", "storage_usage").order_by("-date_joined")[:50]
    recent_audits = AuditLog.objects.all()[:15]
    open_alerts = SuspiciousActivityAlert.objects.filter(is_resolved=False)[:10]

    return render(
        request,
        "administration/dashboard.html",
        {
            "overview": overview,
            "users": users,
            "roles": USER_ROLES,
            "recent_audits": recent_audits,
            "open_alerts": open_alerts,
        },
    )


class AdminOverviewAPIView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        return Response(AdminDashboardService.get_system_overview())


class AdminUserQuotaAPIView(APIView):
    permission_classes = [IsAdminUserRole]

    def post(self, request, user_id):
        target = get_object_or_404(User, id=user_id)
        quota_bytes = int(request.data.get("quota_bytes", 5 * 1024 * 1024 * 1024))
        is_unlimited = bool(request.data.get("is_unlimited", False))
        quota = AdminDashboardService.update_user_quota(
            request.user, target, quota_bytes, is_unlimited=is_unlimited
        )
        return Response({"username": target.username, "quota_bytes": quota.quota_bytes, "is_unlimited": quota.is_unlimited})
