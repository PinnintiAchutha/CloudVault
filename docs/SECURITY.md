# CloudVault Security Guide

## Threat Model & Local-First Isolation

CloudVault operates with **zero external API keys** and **zero third-party cloud dependencies**. All authentication, session tracking, checksum verification, and file storage remain strictly on local infrastructure.

## Authentication & Access Control

- **Password Hashing**: Django's PBKDF2-SHA256 / Argon2-ready password hashers.
- **CSRF & Session Security**: Standard Django CSRF middleware, `HttpOnly` session cookies, and configurable `SecurityPolicy`.
- **Role-Based Access Control (RBAC)**: Enforced at both view and service layers (`core.permissions`, `authentication.permissions`).
- **Share Links**: Protected by cryptographically random tokens (`secrets.token_urlsafe`), optional expiration timestamps, download limits, and read/download/edit permission flags. Unrestricted public directory listing is never exposed.

## Filesystem & Upload Hardening

1. **Path Traversal Prevention**: `core.validators.validate_safe_filename` and `LocalStorageEngine` resolve paths strictly inside `MEDIA_STORAGE_ROOT` and reject `..`, null bytes, and absolute path escapes.
2. **File Validation**: Extension allowlists/blocklists, MIME inspection, and per-upload / per-user quota checks.
3. **Zip-Slip & Zip-Bomb Protection**: `ArchiveService` validates every archive member's normalized path and enforces uncompressed size limits before extraction.
4. **Integrity Verification**: Every stored file and version records a SHA-256 digest (`FileRecord.checksum_sha256`, `FileIntegrityCheck`).

## Auditability

All logins, uploads, downloads, permission changes, share accesses, and suspicious activity alerts are recorded in `audit.AuditLog` and `security.SuspiciousActivityAlert`.
