"""Tests for CloudVault authentication, sessions, local password reset, and RBAC."""
from __future__ import annotations

import pytest
from django.test import RequestFactory
from django.contrib.sessions.middleware import SessionMiddleware
from django.utils import timezone

from authentication.models import LocalPasswordResetToken, User, UserSession
from authentication.permissions import has_minimum_role, has_role
from authentication.services import AuthService
from core.constants import ROLE_ADMIN, ROLE_AUDITOR, ROLE_EDITOR, ROLE_MANAGER, ROLE_VIEWER
from core.exceptions import (
    ConflictError,
    PermissionDeniedError,
    ResourceNotFoundError,
    SecurityViolationError,
    ValidationError,
)


def _attach_session(request):
    mw = SessionMiddleware(lambda r: None)
    mw.process_request(request)
    request.session.save()
    return request


@pytest.mark.django_db
class TestAuthService:
    def test_register_user_creates_user_and_profile(self):
        user = AuthService.register_user(
            username="alice",
            email="alice@cloudvault.local",
            password="ComplexPassword!99",
            first_name="Alice",
            last_name="Smith",
        )
        assert user.username == "alice"
        assert user.profile is not None
        assert user.preferences.theme == "light"

    def test_register_duplicate_username_raises_conflict(self, editor_user):
        with pytest.raises(ConflictError):
            AuthService.register_user(
                username=editor_user.username,
                email="other@cloudvault.local",
                password="ComplexPassword!99",
            )

    def test_register_duplicate_email_raises_conflict(self, editor_user):
        with pytest.raises(ConflictError):
            AuthService.register_user(
                username="new_unique_user",
                email=editor_user.email,
                password="ComplexPassword!99",
            )

    def test_register_weak_password_rejected(self):
        with pytest.raises(ValidationError):
            AuthService.register_user(
                username="weakuser",
                email="weak@cloudvault.local",
                password="123",
            )

    def test_authenticate_user_creates_session(self, user_factory):
        user = user_factory(username="bob", password="StrongPassword!123")
        req = _attach_session(RequestFactory().post("/auth/login/"))
        authed = AuthService.authenticate_user(req, username="bob", password="StrongPassword!123")
        assert authed.id == user.id
        assert UserSession.objects.filter(user=user, is_active=True).count() == 1

    def test_failed_login_triggers_lockout_after_five_attempts(self, user_factory):
        user = user_factory(username="locktest", password="StrongPassword!123")
        req = _attach_session(RequestFactory().post("/auth/login/"))
        for _ in range(5):
            with pytest.raises(PermissionDeniedError):
                AuthService.authenticate_user(req, username="locktest", password="WrongPassword!")
        user.refresh_from_db()
        assert user.is_locked is True
        with pytest.raises(SecurityViolationError):
            AuthService.authenticate_user(req, username="locktest", password="StrongPassword!123")

    def test_change_password_success_and_wrong_current(self, user_factory):
        user = user_factory(username="pwduser", password="OldPassword!123")
        with pytest.raises(PermissionDeniedError):
            AuthService.change_password(user, current_password="Wrong!", new_password="NewPassword!456")
        AuthService.change_password(user, current_password="OldPassword!123", new_password="NewPassword!456")
        assert user.check_password("NewPassword!456")

    def test_local_password_reset_flow(self, user_factory):
        user = user_factory(username="resetme", email="resetme@cloudvault.local", password="OldPassword!123")
        token_obj = AuthService.create_local_reset_token("resetme@cloudvault.local")
        assert token_obj.is_valid
        AuthService.confirm_local_password_reset(token=token_obj.token, new_password="ResetPassword!789")
        user.refresh_from_db()
        token_obj.refresh_from_db()
        assert user.check_password("ResetPassword!789")
        assert not token_obj.is_valid

    def test_expired_reset_token_rejected(self, user_factory):
        user = user_factory(username="expired_tok")
        tok = LocalPasswordResetToken.objects.create(
            user=user,
            token="expired-token-123",
            expires_at=timezone.now() - timezone.timedelta(minutes=5),
        )
        with pytest.raises(ValidationError):
            AuthService.confirm_local_password_reset(token=tok.token, new_password="ValidPassword!999")

    def test_create_reset_token_unknown_user_raises_not_found(self):
        with pytest.raises(ResourceNotFoundError):
            AuthService.create_local_reset_token("nonexistent_user@example.com")

    def test_revoke_session(self, user_factory):
        user = user_factory(username="sessuser")
        sess = UserSession.objects.create(user=user, session_key="abc123", is_active=True)
        AuthService.revoke_session(user, sess.id)
        sess.refresh_from_db()
        assert sess.is_active is False


@pytest.mark.django_db
class TestAuthAPIsAndRBAC:
    def test_api_register_and_login_jwt(self, api_client):
        reg = api_client.post(
            "/auth/api/register/",
            {
                "username": "apiuser",
                "email": "apiuser@cloudvault.local",
                "password": "ApiPassword!2026",
            },
            format="json",
        )
        assert reg.status_code == 201
        assert "access" in reg.data["tokens"]

        login_resp = api_client.post(
            "/auth/api/login/",
            {"username": "apiuser", "password": "ApiPassword!2026"},
            format="json",
        )
        assert login_resp.status_code == 200
        token = login_resp.data["tokens"]["access"]

        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        me = api_client.get("/auth/api/me/")
        assert me.status_code == 200
        assert me.data["username"] == "apiuser"

    @pytest.mark.parametrize(
        "role,min_role,expected",
        [
            (ROLE_ADMIN, ROLE_VIEWER, True),
            (ROLE_MANAGER, ROLE_EDITOR, True),
            (ROLE_EDITOR, ROLE_MANAGER, False),
            (ROLE_VIEWER, ROLE_EDITOR, False),
            (ROLE_AUDITOR, ROLE_VIEWER, True),
        ],
    )
    def test_rbac_role_hierarchy(self, user_factory, role, min_role, expected):
        u = user_factory(role=role)
        assert has_minimum_role(u, min_role) is expected
        assert has_role(u, role) is True
