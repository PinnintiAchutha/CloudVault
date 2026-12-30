# CloudVault REST API Documentation

All API endpoints live under `/api/v1/` and require authentication unless explicitly noted (such as health checks and public share-link token resolution).

## Authentication

CloudVault uses Django session authentication and JWT Bearer tokens via `rest_framework_simplejwt` (no external auth providers).

- `POST /api/v1/auth/register/` — Register a new local user account.
- `POST /api/v1/auth/login/` — Authenticate and obtain session / JWT tokens.
- `POST /api/v1/auth/logout/` — Invalidate current session.
- `POST /api/v1/auth/password-reset/` — Generate a local password reset token.
- `POST /api/v1/auth/password-reset/confirm/` — Confirm local password reset.
- `GET /api/v1/auth/sessions/` — List active user sessions.

## Files & Folders

- `GET /api/v1/files/` — List files with pagination, filtering, and sorting.
- `POST /api/v1/files/upload/` — Multipart upload with validation, SHA-256 checksum, and metadata extraction.
- `GET /api/v1/files/<uuid:id>/download/` — Authenticated file download with audit logging.
- `POST /api/v1/files/<uuid:id>/copy/` — Copy file to target folder.
- `POST /api/v1/files/<uuid:id>/move/` — Move file to target folder.
- `DELETE /api/v1/files/<uuid:id>/` — Soft-delete file into Recycle Bin.
- `GET /api/v1/folders/` — List folders.
- `POST /api/v1/folders/` — Create folder.
- `GET /api/v1/folders/tree/` — Retrieve hierarchical folder tree.

## Sharing, Versioning & Search

- `GET /api/v1/sharing/files/` — List file shares.
- `POST /api/v1/sharing/files/` — Create internal or token-based file share with expiration and permissions.
- `GET /api/v1/versioning/files/<uuid:file_id>/versions/` — List versions for a file.
- `POST /api/v1/versioning/files/<uuid:file_id>/versions/` — Upload a new version (SHA-256 deduplicated).
- `POST /api/v1/versioning/versions/<uuid:version_id>/restore/` — Restore a previous version.
- `GET /api/v1/search/?q=<query>` — Full-text and metadata search across filenames, extensions, owners, and extracted document text.

## Storage, Collaboration, Audit & Backups

- `GET /api/v1/storage/quota/` — Current user storage quota and consumption breakdown.
- `GET /api/v1/analytics/storage/` — Chart.js-ready storage analytics datasets.
- `GET /api/v1/collaboration/teams/` — List and manage teams & workspaces.
- `GET /api/v1/notifications/` — List internal notifications.
- `GET /api/v1/audit/logs/` — Query audit logs (admin/staff).
- `GET /api/v1/backups/` — List backups and trigger local backup/verify/restore operations.
- `GET /api/v1/admin/overview/` — System-wide admin statistics and health.
