# CloudVault System Architecture

## 1. Overview
CloudVault is a 100% self-hosted, enterprise-grade File Management and Document Storage Platform built with Python 3.12, Django 6, Django REST Framework, Bootstrap 5, and Chart.js.

## 2. Core Design Principles
- **Zero External API Keys**: All file storage, metadata extraction, full-text indexing, document previews, notifications, and backups run locally on the host filesystem and SQLite/PostgreSQL.
- **Separation of Metadata and Binary Payloads**: Database tables store structured metadata, SHA-256 checksums, permissions, and audit trails; binary file contents live in sharded directories under `MEDIA_STORAGE_ROOT`.
- **Service-Layer Architecture**: Every Django app separates `models.py` (persistence), `services.py` (business logic & transaction boundaries), `serializers.py` (API contracts), and `views.py` (thin HTTP/DRF adapters).

## 3. Application Modules
1. `core`: Base abstract models (`UUIDModel`, `TimeStampedModel`, `SoftDeleteModel`), security validators, SHA-256 streaming utilities, middleware (`RequestContextMiddleware`, `SecurityHeadersMiddleware`), management commands, and Celery tasks.
2. `authentication`: Custom `User` model with RBAC roles (`admin`, `manager`, `editor`, `viewer`, `auditor`), lockout protection, `UserSession` tracking, and `LocalPasswordResetToken`.
3. `users`: `UserProfile`, `UserPreferences` (dark/light theme, view mode), and `UserActivity` timeline.
4. `security`: `SecurityPolicy`, `IPBlocklist`, `SuspiciousActivityAlert`, and `FileIntegrityCheck`.
5. `audit`: Immutable `AuditLog`, `UploadHistory`, `DownloadHistory`, `LoginHistory`, and CSV/JSON compliance exporters.
6. `folders`: `Folder` hierarchy with cycle-safe move, recursive copy, `FolderPermission`, and `StarredFolder`.
7. `files`: `FileRecord`, `FileMetadata`, `FilePermission`, `FileTag`, `Favorite`, `LocalStorageEngine`, `ArchiveService` (ZIP creation & Zip-Slip-safe extraction).
8. `storage`: `StorageQuota`, `StorageUsage`, `StorageAlert`, duplicate detection, and optimization reporting.
9. `analytics`: Chart.js-ready datasets for storage by category, folder breakdown, and 14-day activity trends.
10. `sharing`: Internal user sharing and expiring, password-protected local share links (`FileShare`, `FolderShare`, `ShareAccessLog`).
11. `versioning`: Immutable `FileVersion` snapshots, SHA-256 deduplication, metadata comparison, restore, and `VersionRetentionPolicy`.
12. `search`: Local text extraction (TXT, CSV, PDF, DOCX, XLSX), SQLite FTS5 virtual table (`cv_files_fts`), `SearchIndex`, and `SearchHistory`.
13. `previews`: Local rendering engine (`PreviewEngine`) for PDFs, images, text/code, CSV/TSV, DOCX, and XLSX.
14. `recyclebin`: Soft deletion, restoration, bulk restore, `TrashRetentionPolicy`, and confirmed permanent purge.
15. `collaboration`: `Team`, `TeamMember`, `Workspace`, `DocumentComment`, and `TeamActivity`.
16. `notifications`: Internal database-backed `Notification` center.
17. `backups`: Local ZIP backup creation (`BackupRecord`), `BackupSchedule`, SHA-256 verification, and staged non-destructive `RestoreRecord`.
18. `administration`: System health, disk usage, user/role/quota management.

## 4. Request Lifecycle
1. `RequestContextMiddleware` assigns a correlation `X-Request-ID`.
2. `SecurityHeadersMiddleware` applies `X-Content-Type-Options`, `Referrer-Policy`, and `Permissions-Policy`.
3. Authentication & RBAC checks enforce session/JWT identity and role permissions.
4. Service layer executes atomic database updates, local storage I/O, search indexing, and `AuditService` logging.
