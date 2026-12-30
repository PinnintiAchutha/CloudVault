# CloudVault Developer Guide

## Repository Layout

CloudVault is organized into modular Django apps (`authentication`, `users`, `files`, `folders`, `storage`, `sharing`, `versioning`, `search`, `previews`, `recyclebin`, `collaboration`, `security`, `audit`, `notifications`, `backups`, `analytics`, `administration`, and `core`).

Each app follows a consistent layering pattern:
- `models.py`: Normalized ORM models with indexes and constraints.
- `services.py`: Business logic and transaction boundaries.
- `serializers.py`: DRF serializers for REST API contracts.
- `forms.py`: Django forms for server-rendered Bootstrap 5 views.
- `views.py`: Web views and DRF viewsets/APIViews.
- `urls.py`: App-level URL routing.
- `tests/`: Module-specific automated tests.

## Local Development Setup

```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

## Coding Standards

- Follow PEP 8, type hints, and concise docstrings.
- Keep business logic inside `services.py` rather than fat views.
- Never introduce external API keys or cloud SDK dependencies.
- Add unit and integration tests for every new endpoint or service method.
