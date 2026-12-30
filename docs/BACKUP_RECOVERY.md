# CloudVault Backup & Recovery Guide

## 1. Local Backup Architecture
CloudVault creates self-contained, SHA-256-verified ZIP archives in `BACKUPS_STORAGE_ROOT`:
- **Full Backup (`full`)**: Includes an online SQLite database snapshot (`sqlite3.Connection.backup`) plus all files in `MEDIA_STORAGE_ROOT` and a `manifest.json`.
- **Database Only (`database`)**: Snapshots the database only.
- **Files Only (`files`)**: Archives `MEDIA_STORAGE_ROOT` only.

## 2. Creating & Verifying Backups
- **Web UI**: Navigate to **Backups** (`/backups/`) as an Administrator.
- **CLI**:
  ```bash
  python manage.py run_scheduled_backup
  ```
- **Verification**: Click **Verify** (or call `POST /backups/api/records/<id>/verify/`) to recompute the SHA-256 digest and run `zipfile.testzip()` across every archive member.

## 3. Safe Non-Destructive Restore
`BackupService.restore_backup_safely()` never blindly overwrites active user files:
1. Verifies the backup archive SHA-256 checksum and ZIP integrity.
2. Extracts contents into an isolated staging directory (`backups_storage/restores/restore_<id>_<ts>/`).
3. With `overwrite_missing_only=True` (default), restores only files missing from `MEDIA_STORAGE_ROOT`, skipping existing active files.
4. Writes a `RestoreRecord` audit report detailing restored and skipped counts.
