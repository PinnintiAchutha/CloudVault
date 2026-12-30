"""Management command to seed local demo users, folders, and sample documents."""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand

from authentication.services import AuthService
from core.constants import ROLE_ADMIN, ROLE_AUDITOR, ROLE_EDITOR
from files.services import FileService
from folders.services import FolderService

User = get_user_model()


class Command(BaseCommand):
    help = "Seed local demo users, folders, and sample documents for CloudVault."

    def handle(self, *args, **options):
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@cloudvault.local", "AdminPass!2026")
            self.stdout.write(self.style.SUCCESS("Created superuser 'admin'."))

        if not User.objects.filter(username="auditor").exists():
            AuthService.register_user(
                username="auditor",
                email="auditor@cloudvault.local",
                password="AuditorPass!2026",
                role=ROLE_AUDITOR,
            )

        if not User.objects.filter(username="demo").exists():
            demo = AuthService.register_user(
                username="demo",
                email="demo@cloudvault.local",
                password="DemoPass!2026",
                first_name="Demo",
                last_name="User",
                role=ROLE_EDITOR,
            )
            docs = FolderService.create_folder(owner=demo, name="Enterprise Docs")
            FileService.upload_file(
                owner=demo,
                uploaded_file=SimpleUploadedFile("welcome.txt", b"Welcome to CloudVault local storage!"),
                folder=docs,
            )
            FileService.upload_file(
                owner=demo,
                uploaded_file=SimpleUploadedFile("budget.csv", b"Quarter,Budget\nQ1,50000\nQ2,62000\n"),
                folder=docs,
            )
            self.stdout.write(self.style.SUCCESS("Seeded demo user and sample files."))
        else:
            self.stdout.write("Demo data already exists.")
