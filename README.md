# CloudVault – Enterprise File Management and Document Storage Platform

CloudVault is a self-hosted, enterprise-grade file management and document storage platform built with Python, Django, Django REST Framework, Bootstrap 5, and Chart.js.

## Key Principles
- **Zero External API Keys**: 100% local execution using the server filesystem, SQLite (development) / PostgreSQL (production), and local Python processing.
- **Enterprise Security**: SHA-256 checksum integrity verification, path-traversal protection, role-based access control (RBAC), audit logging, and CSRF/session hardening.
- **Complete Feature Set**: File & folder management, storage quotas & analytics, secure local sharing with expiration, content-hash version control, full-text & metadata search, local document preview (PDF, images, text, CSV, DOCX, XLSX), recycle bin with retention policies, team workspaces & collaboration, internal notifications, local backup & recovery, and an admin dashboard.

## Quick Start

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Running Tests

```bash
pytest
```
