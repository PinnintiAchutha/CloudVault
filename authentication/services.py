"""Authentication, session management, and local password reset services."""
from __future__ import annotations

import logging
from datetime import timedelta

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone

from authentication.models import LocalPasswordResetToken, User, UserSession
from core.constants import ROLE_EDITOR
from core.exceptions import (
    ConflictError,
    PermissionDeniedError,
    ResourceNotFoundError,
    SecurityViolationError,
    ValidationError,
)
from core.utils import generate_secure_token, get_client_ip
from users.models import UserActivity

logger = logging.getLogger("cloudvault")


class AuthService:
    """Service layer for registration, login, logout, password reset, and sessions."""

    @staticmethod
    @transaction.atomic
    def register_user(
        *,
        username: str,
        email: str,
        password: str,
        first_name: str = "",
        last_name: str = "",
        role: str = ROLE_EDITOR,
        ip_address: str | None = None,
    ) -> User:
        """Register a new user, validate password strength, and provision storage quota."""
        username = username.strip()
        email = email.strip().lower()

        if User.objects.filter(username__iexact=username).exists():
            raise ConflictError(f"Username '{username}' is already taken.")
        if User.objects.filter(email__iexact=email).exists():
            raise ConflictError(f"Email '{email}' is already registered.")

        temp_user = User(username=username, email=email, first_name=first_name, last_name=last_name)
        try:
            validate_password(password, user=temp_user)
        except DjangoValidationError as exc:
            raise ValidationError(" ".join(exc.messages)) from exc

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            role=role,
            last_login_ip=ip_address,
        )

        UserActivity.objects.create(
            user=user,
            action="user.registered",
            target_type="User",
            target_id=str(user.id),
            description="Account registered.",
            ip_address=ip_address,
        )
        logger.info("Registered new user: %s", user.username)
        return user

    @staticmethod
    def authenticate_user(request, *, username: str, password: str) -> User:
        """Authenticate user with lockout protection and session tracking."""
        ip_address = get_client_ip(request)
        existing = User.objects.filter(username__iexact=username.strip()).first()

        if existing and existing.is_locked:
            raise SecurityViolationError(
                "Account is temporarily locked due to repeated failed login attempts."
            )

        user = authenticate(request, username=username.strip(), password=password)
        if user is None:
            if existing:
                existing.record_failed_login()
                UserActivity.objects.create(
                    user=existing,
                    action="auth.login_failed",
                    target_type="User",
                    target_id=str(existing.id),
                    description="Failed login attempt.",
                    ip_address=ip_address,
                )
            raise PermissionDeniedError("Invalid username or password.")

        if not user.is_active:
            raise PermissionDeniedError("This account has been deactivated.")

        user.reset_failed_logins(ip_address=ip_address)
        login(request, user)

        if not request.session.session_key:
            request.session.save()

        UserSession.objects.create(
            user=user,
            session_key=request.session.session_key or generate_secure_token(16),
            ip_address=ip_address,
            user_agent=request.META.get("HTTP_USER_AGENT", "")[:500],
            expires_at=timezone.now() + timedelta(days=7),
        )

        UserActivity.objects.create(
            user=user,
            action="auth.login",
            target_type="User",
            target_id=str(user.id),
            description="Signed in successfully.",
            ip_address=ip_address,
        )
        return user

    @staticmethod
    def logout_user(request) -> None:
        """Log out current user and mark their session inactive."""
        user = getattr(request, "user", None)
        session_key = getattr(getattr(request, "session", None), "session_key", None)
        if user and user.is_authenticated:
            if session_key:
                UserSession.objects.filter(
                    user=user, session_key=session_key, is_active=True
                ).update(is_active=False)
            UserActivity.objects.create(
                user=user,
                action="auth.logout",
                target_type="User",
                target_id=str(user.id),
                description="Signed out.",
                ip_address=get_client_ip(request),
            )
        logout(request)

    @staticmethod
    def change_password(user: User, *, current_password: str, new_password: str, ip_address: str | None = None) -> None:
        """Verify current password, validate new password, and update password."""
        if not user.check_password(current_password):
            raise PermissionDeniedError("Current password is incorrect.")
        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            raise ValidationError(" ".join(exc.messages)) from exc

        user.set_password(new_password)
        user.password_changed_at = timezone.now()
        user.save(update_fields=["password", "password_changed_at"])

        UserActivity.objects.create(
            user=user,
            action="auth.password_changed",
            target_type="User",
            target_id=str(user.id),
            description="Password changed.",
            ip_address=ip_address,
        )

    @staticmethod
    def create_local_reset_token(email_or_username: str, ip_address: str | None = None) -> LocalPasswordResetToken:
        """Generate a local password reset token (valid for 1 hour)."""
        identifier = email_or_username.strip()
        user = (
            User.objects.filter(email__iexact=identifier).first()
            or User.objects.filter(username__iexact=identifier).first()
        )
        if not user:
            raise ResourceNotFoundError("No user found matching that username or email.")

        # Invalidate previous unused tokens for this user
        LocalPasswordResetToken.objects.filter(user=user, used_at__isnull=True).update(
            used_at=timezone.now()
        )
        token_obj = LocalPasswordResetToken.objects.create(
            user=user,
            token=generate_secure_token(32),
            expires_at=timezone.now() + timedelta(hours=1),
            requested_ip=ip_address,
        )
        UserActivity.objects.create(
            user=user,
            action="auth.password_reset_requested",
            target_type="User",
            target_id=str(user.id),
            description="Local password reset token generated.",
            ip_address=ip_address,
        )
        return token_obj

    @staticmethod
    @transaction.atomic
    def confirm_local_password_reset(*, token: str, new_password: str, ip_address: str | None = None) -> User:
        """Validate local reset token and set new password."""
        token_obj = LocalPasswordResetToken.objects.select_related("user").filter(token=token).first()
        if not token_obj or not token_obj.is_valid:
            raise ValidationError("Invalid or expired password reset token.")

        user = token_obj.user
        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            raise ValidationError(" ".join(exc.messages)) from exc

        user.set_password(new_password)
        user.password_changed_at = timezone.now()
        user.failed_login_attempts = 0
        user.locked_until = None
        user.save(update_fields=["password", "password_changed_at", "failed_login_attempts", "locked_until"])
        token_obj.mark_used()

        UserActivity.objects.create(
            user=user,
            action="auth.password_reset_completed",
            target_type="User",
            target_id=str(user.id),
            description="Password reset completed via local token.",
            ip_address=ip_address,
        )
        return user

    @staticmethod
    def revoke_session(user: User, session_id) -> None:
        """Revoke a specific UserSession belonging to user."""
        session = UserSession.objects.filter(id=session_id, user=user).first()
        if not session:
            raise ResourceNotFoundError("Session not found.")
        session.revoke()
        UserActivity.objects.create(
            user=user,
            action="auth.session_revoked",
            target_type="UserSession",
            target_id=str(session.id),
            description=f"Revoked session from {session.ip_address or 'unknown IP'}.",
        )
