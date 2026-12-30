"""Web and DRF API views for CloudVault authentication and session management."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from authentication.forms import (
    ChangePasswordForm,
    LocalPasswordResetConfirmForm,
    LocalPasswordResetRequestForm,
    LoginForm,
    RegistrationForm,
)
from authentication.models import UserSession
from authentication.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserSerializer,
    UserSessionSerializer,
)
from authentication.services import AuthService
from core.exceptions import CloudVaultError
from core.utils import get_client_ip


# ---------------------------------------------------------------------------
# Web Views
# ---------------------------------------------------------------------------


def login_page(request):
    if request.user.is_authenticated:
        return redirect("dashboard_home")
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            AuthService.authenticate_user(
                request,
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password"],
            )
            messages.success(request, "Welcome back to CloudVault.")
            next_url = request.GET.get("next") or "/dashboard/"
            return redirect(next_url)
        except CloudVaultError as exc:
            messages.error(request, exc.message)
    return render(request, "authentication/login.html", {"form": form})


def register_page(request):
    if request.user.is_authenticated:
        return redirect("dashboard_home")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            user = AuthService.register_user(
                username=form.cleaned_data["username"],
                email=form.cleaned_data["email"],
                password=form.cleaned_data["password"],
                first_name=form.cleaned_data.get("first_name", ""),
                last_name=form.cleaned_data.get("last_name", ""),
                ip_address=get_client_ip(request),
            )
            AuthService.authenticate_user(
                request,
                username=user.username,
                password=form.cleaned_data["password"],
            )
            messages.success(request, "Account created successfully.")
            return redirect("/dashboard/")
        except CloudVaultError as exc:
            messages.error(request, exc.message)
    return render(request, "authentication/register.html", {"form": form})


@login_required
@require_POST
def logout_page(request):
    AuthService.logout_user(request)
    messages.info(request, "You have been signed out.")
    return redirect("auth_login")


def password_reset_request_page(request):
    form = LocalPasswordResetRequestForm(request.POST or None)
    generated_token = None
    if request.method == "POST" and form.is_valid():
        try:
            token_obj = AuthService.create_local_reset_token(
                form.cleaned_data["identifier"],
                ip_address=get_client_ip(request),
            )
            generated_token = token_obj.token
            messages.success(
                request,
                "Local password reset token generated. Use it below to set a new password.",
            )
        except CloudVaultError as exc:
            messages.error(request, exc.message)
    return render(
        request,
        "authentication/password_reset.html",
        {"form": form, "generated_token": generated_token},
    )


def password_reset_confirm_page(request):
    form = LocalPasswordResetConfirmForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            AuthService.confirm_local_password_reset(
                token=form.cleaned_data["token"],
                new_password=form.cleaned_data["new_password"],
                ip_address=get_client_ip(request),
            )
            messages.success(request, "Password has been reset. You may now sign in.")
            return redirect("auth_login")
        except CloudVaultError as exc:
            messages.error(request, exc.message)
    return render(request, "authentication/password_reset_confirm.html", {"form": form})


@login_required
@require_POST
def change_password_page(request):
    form = ChangePasswordForm(request.POST)
    if form.is_valid():
        try:
            AuthService.change_password(
                request.user,
                current_password=form.cleaned_data["current_password"],
                new_password=form.cleaned_data["new_password"],
                ip_address=get_client_ip(request),
            )
            messages.success(request, "Password updated successfully.")
        except CloudVaultError as exc:
            messages.error(request, exc.message)
    else:
        messages.error(request, "Please check your password fields.")
    return redirect("user_settings")


# ---------------------------------------------------------------------------
# DRF API Views
# ---------------------------------------------------------------------------


class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = AuthService.register_user(
            ip_address=get_client_ip(request),
            **serializer.validated_data,
        )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "tokens": {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                },
            },
            status=status.HTTP_201_CREATED,
        )


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = AuthService.authenticate_user(
            request,
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "tokens": {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                },
            }
        )


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        AuthService.logout_user(request)
        return Response({"detail": "Signed out successfully."})


class MeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AuthService.change_password(
            request.user,
            current_password=serializer.validated_data["current_password"],
            new_password=serializer.validated_data["new_password"],
            ip_address=get_client_ip(request),
        )
        return Response({"detail": "Password updated successfully."})


class PasswordResetRequestAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = AuthService.create_local_reset_token(
            serializer.validated_data["identifier"],
            ip_address=get_client_ip(request),
        )
        return Response(
            {
                "detail": "Local password reset token generated.",
                "token": token_obj.token,
                "expires_at": token_obj.expires_at,
            }
        )


class PasswordResetConfirmAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AuthService.confirm_local_password_reset(
            token=serializer.validated_data["token"],
            new_password=serializer.validated_data["new_password"],
            ip_address=get_client_ip(request),
        )
        return Response({"detail": "Password reset completed."})


class UserSessionListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sessions = UserSession.objects.filter(user=request.user).order_by("-last_activity")
        return Response(UserSessionSerializer(sessions, many=True).data)


class UserSessionRevokeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, session_id):
        AuthService.revoke_session(request.user, session_id)
        return Response({"detail": "Session revoked."})
