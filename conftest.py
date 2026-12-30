"""Shared pytest fixtures for CloudVault test suites."""
from __future__ import annotations

import io
import uuid
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from rest_framework.test import APIClient

from core.constants import ROLE_ADMIN, ROLE_AUDITOR, ROLE_EDITOR, ROLE_MANAGER, ROLE_VIEWER
from files.storage_engine import storage_engine

User = get_user_model()


@pytest.fixture(autouse=True)
def isolated_storage_roots(tmp_path: Path, settings):
    """Isolate local file storage and backup directories per test."""
    media_root = tmp_path / "media_storage"
    backups_root = tmp_path / "backups_storage"
    temp_root = media_root / "_tmp"
    media_root.mkdir(parents=True, exist_ok=True)
    backups_root.mkdir(parents=True, exist_ok=True)
    temp_root.mkdir(parents=True, exist_ok=True)

    settings.MEDIA_STORAGE_ROOT = media_root
    settings.BACKUPS_STORAGE_ROOT = backups_root
    settings.TEMP_STORAGE_ROOT = temp_root
    storage_engine.root = media_root.resolve()
    yield


@pytest.fixture
def user_factory(db):
    """Factory fixture to create CloudVault users with specified roles."""
    def _create_user(
        username: str | None = None,
        email: str | None = None,
        password: str = "StrongPass!2026",
        role: str = ROLE_EDITOR,
        is_superuser: bool = False,
        is_staff: bool = False,
    ):
        uid = uuid.uuid4().hex[:8]
        uname = username or f"user_{uid}"
        mail = email or f"{uname}@cloudvault.local"
        if is_superuser:
            return User.objects.create_superuser(username=uname, email=mail, password=password)
        return User.objects.create_user(
            username=uname,
            email=mail,
            password=password,
            role=role,
            is_staff=is_staff,
        )
    return _create_user


@pytest.fixture
def editor_user(user_factory):
    return user_factory(username="editor_one", role=ROLE_EDITOR)


@pytest.fixture
def second_user(user_factory):
    return user_factory(username="editor_two", role=ROLE_EDITOR)


@pytest.fixture
def viewer_user(user_factory):
    return user_factory(username="viewer_one", role=ROLE_VIEWER)


@pytest.fixture
def manager_user(user_factory):
    return user_factory(username="manager_one", role=ROLE_MANAGER)


@pytest.fixture
def auditor_user(user_factory):
    return user_factory(username="auditor_one", role=ROLE_AUDITOR)


@pytest.fixture
def admin_user(user_factory):
    return user_factory(username="admin_one", role=ROLE_ADMIN, is_superuser=True, is_staff=True)


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_api_client(editor_user):
    client = APIClient()
    client.force_authenticate(user=editor_user)
    return client


@pytest.fixture
def admin_api_client(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture
def web_client(editor_user):
    client = Client()
    client.force_login(editor_user)
    return client


@pytest.fixture
def sample_text_file():
    return SimpleUploadedFile("notes.txt", b"CloudVault enterprise document content.\nLine 2.", content_type="text/plain")


@pytest.fixture
def sample_csv_file():
    return SimpleUploadedFile("report.csv", b"id,name,amount\n1,Alpha,100\n2,Beta,250\n", content_type="text/csv")


@pytest.fixture
def sample_png_bytes():
    from PIL import Image

    buf = io.BytesIO()
    img = Image.new("RGB", (64, 48), color=(37, 99, 235))
    img.save(buf, format="PNG")
    return buf.getvalue()
