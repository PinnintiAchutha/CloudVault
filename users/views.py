"""Web and DRF API views for user settings, preferences, and activity."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from authentication.forms import ChangePasswordForm
from authentication.models import UserSession
from core.utils import get_client_ip
from users.forms import UserPreferencesForm, UserProfileForm
from users.models import UserActivity, UserPreferences, UserProfile
from users.serializers import (
    UserActivitySerializer,
    UserPreferencesSerializer,
    UserProfileSerializer,
)
from users.services import UserService


@login_required
def settings_page(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    prefs, _ = UserPreferences.objects.get_or_create(user=request.user)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_profile":
            form = UserProfileForm(request.POST)
            if form.is_valid():
                UserService.update_profile(
                    request.user, form.cleaned_data, ip_address=get_client_ip(request)
                )
                messages.success(request, "Profile updated.")
                return redirect("user_settings")
        elif action == "update_preferences":
            form = UserPreferencesForm(request.POST)
            if form.is_valid():
                UserService.update_preferences(request.user, form.cleaned_data)
                messages.success(request, "Preferences saved.")
                return redirect("user_settings")

    profile_form = UserProfileForm(
        initial={
            "first_name": request.user.first_name,
            "last_name": request.user.last_name,
            "department": profile.department,
            "job_title": profile.job_title,
            "phone_number": profile.phone_number,
            "location": profile.location,
            "bio": profile.bio,
        }
    )
    prefs_form = UserPreferencesForm(
        initial={
            "theme": prefs.theme,
            "default_view_mode": prefs.default_view_mode,
            "items_per_page": prefs.items_per_page,
            "timezone_name": prefs.timezone_name,
            "show_hidden_files": prefs.show_hidden_files,
            "notify_on_share": prefs.notify_on_share,
            "notify_on_upload": prefs.notify_on_upload,
            "notify_on_quota_warning": prefs.notify_on_quota_warning,
        }
    )
    sessions = UserSession.objects.filter(user=request.user, is_active=True)[:10]
    activities = UserActivity.objects.filter(user=request.user)[:20]

    return render(
        request,
        "users/settings.html",
        {
            "profile_form": profile_form,
            "prefs_form": prefs_form,
            "password_form": ChangePasswordForm(),
            "sessions": sessions,
            "activities": activities,
        },
    )


class UserProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return Response(UserProfileSerializer(profile).data)

    def patch(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        user_data = data.pop("user", {})
        data.update(user_data)
        updated = UserService.update_profile(
            request.user, data, ip_address=get_client_ip(request)
        )
        return Response(UserProfileSerializer(updated).data)


class UserPreferencesAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prefs, _ = UserPreferences.objects.get_or_create(user=request.user)
        return Response(UserPreferencesSerializer(prefs).data)

    def patch(self, request):
        prefs, _ = UserPreferences.objects.get_or_create(user=request.user)
        serializer = UserPreferencesSerializer(prefs, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = UserService.update_preferences(request.user, serializer.validated_data)
        return Response(UserPreferencesSerializer(updated).data)


class ToggleThemeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        new_theme = UserService.toggle_theme(request.user)
        return Response({"theme": new_theme})


class UserActivityListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = UserActivity.objects.filter(user=request.user).order_by("-created_at")[:50]
        return Response(UserActivitySerializer(qs, many=True).data)
