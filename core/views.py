"""Landing and User Dashboard views for CloudVault."""
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from analytics.services import AnalyticsService
from files.models import Favorite, FileRecord
from folders.models import Folder
from notifications.models import Notification
from sharing.models import FileShare
from users.models import UserActivity


def landing_page(request):
    if request.user.is_authenticated:
        return redirect("dashboard_home")
    return render(request, "landing.html")


@login_required
def dashboard_home(request):
    analytics = AnalyticsService.full_analytics_payload(request.user)
    recent_files = FileRecord.objects.filter(owner=request.user).order_by("-updated_at")[:8]
    recent_folders = Folder.objects.filter(owner=request.user).order_by("-updated_at")[:6]
    favorites_count = Favorite.objects.filter(user=request.user, file__is_deleted=False).count()
    shared_with_me_count = FileShare.objects.filter(shared_with=request.user, is_revoked=False).count()
    activities = UserActivity.objects.filter(user=request.user)[:8]
    unread_notifications = Notification.objects.filter(recipient=request.user, is_read=False)[:5]

    return render(
        request,
        "dashboard/index.html",
        {
            "analytics": analytics,
            "summary": analytics["summary"],
            "recent_files": recent_files,
            "recent_folders": recent_folders,
            "favorites_count": favorites_count,
            "shared_with_me_count": shared_with_me_count,
            "activities": activities,
            "unread_notifications": unread_notifications,
        },
    )
