"""URL routing for authentication web pages and API endpoints."""
from __future__ import annotations

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from authentication import views

urlpatterns = [
    # Web routes
    path("login/", views.login_page, name="auth_login"),
    path("register/", views.register_page, name="auth_register"),
    path("logout/", views.logout_page, name="auth_logout"),
    path("password-reset/", views.password_reset_request_page, name="auth_password_reset"),
    path("password-reset/confirm/", views.password_reset_confirm_page, name="auth_password_reset_confirm"),
    path("password-change/", views.change_password_page, name="auth_password_change"),
    # API routes
    path("api/register/", views.RegisterAPIView.as_view(), name="api_auth_register"),
    path("api/login/", views.LoginAPIView.as_view(), name="api_auth_login"),
    path("api/logout/", views.LogoutAPIView.as_view(), name="api_auth_logout"),
    path("api/me/", views.MeAPIView.as_view(), name="api_auth_me"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="api_token_refresh"),
    path("api/password-change/", views.ChangePasswordAPIView.as_view(), name="api_password_change"),
    path("api/password-reset/", views.PasswordResetRequestAPIView.as_view(), name="api_password_reset"),
    path("api/password-reset/confirm/", views.PasswordResetConfirmAPIView.as_view(), name="api_password_reset_confirm"),
    path("api/sessions/", views.UserSessionListAPIView.as_view(), name="api_user_sessions"),
    path("api/sessions/<uuid:session_id>/revoke/", views.UserSessionRevokeAPIView.as_view(), name="api_user_session_revoke"),
]
