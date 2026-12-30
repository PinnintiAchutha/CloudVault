# CloudVault Database Documentation

## 1. Supported Engines
- **Development / Local**: SQLite 3 (`django.db.backends.sqlite3`) with SQLite FTS5 virtual table (`cv_files_fts`).
- **Production**: PostgreSQL 16 (`django.db.backends.postgresql`) configured via `CLOUDVAULT_DB_ENGINE=postgresql`.

## 2. Core Tables & Relationships

| Table | Model | Purpose | Key Indexes / Constraints |
|---|---|---|---|
| `cv_users` | `authentication.User` | Custom UUID user with RBAC role & lockout | `username` (unique), `email` (unique), `(role, is_active)` |
| `cv_user_sessions` | `authentication.UserSession` | Active & historical login sessions | `(user, is_active)` |
| `cv_password_reset_tokens` | `authentication.LocalPasswordResetToken` | Local expiring password reset tokens | `token` (unique) |
| `cv_user_profiles` | `users.UserProfile` | Department, job title, bio, location | `user_id` (1:1) |
| `cv_user_preferences` | `users.UserPreferences` | Theme, view mode, notification prefs | `user_id` (1:1) |
| `cv_user_activities` | `users.UserActivity` | User activity feed | `(user, action)`, `(user, -created_at)` |
| `cv_folders` | `folders.Folder` | Hierarchical folders with soft delete | `unique_active_folder_name_per_parent`, `(owner, parent, is_deleted)` |
| `cv_folder_permissions` | `folders.FolderPermission` | Per-user folder ACL | `unique_together(folder, user)` |
| `cv_starred_folders` | `folders.StarredFolder` | User starred folders | `unique_together(user, folder)` |
| `cv_files` | `files.FileRecord` | File metadata & SHA-256 checksum | `(owner, folder, is_deleted)`, `(owner, extension)`, `sha256_checksum` |
| `cv_file_metadata` | `files.FileMetadata` | Extracted dimensions, pages, words, sheets | `file_id` (1:1) |
| `cv_file_permissions` | `files.FilePermission` | Per-user file ACL | `unique_together(file, user)` |
| `cv_file_tags` | `files.FileTag` | File tags | `unique_together(file, name)` |
| `cv_favorites` | `files.Favorite` | Starred files | `unique_together(user, file)` |
| `cv_file_versions` | `versioning.FileVersion` | Immutable version history | `unique_together(file, version_number)` |
| `cv_file_shares` | `sharing.FileShare` | Internal & token-protected file shares | `share_token` (unique), `(shared_with, is_revoked)` |
| `cv_folder_shares` | `sharing.FolderShare` | Folder shares | `share_token` (unique) |
| `cv_share_access_logs` | `sharing.ShareAccessLog` | Share link view/download logs | `created_at` |
| `cv_search_index` | `search.SearchIndex` | Extracted document text | `file_id` (1:1) |
| `cv_search_history` | `search.SearchHistory` | User search queries & filters | `-created_at` |
| `cv_trash_items` | `recyclebin.TrashItem` | Soft-deleted item tracking | `(owner, restored_at, permanently_deleted_at)` |
| `cv_teams` | `collaboration.Team` | Enterprise teams | `slug` (unique) |
| `cv_team_members` | `collaboration.TeamMember` | Team membership & role | `unique_together(team, user)` |
| `cv_workspaces` | `collaboration.Workspace` | Team workspaces linked to root folder | `root_folder_id` (1:1) |
| `cv_document_comments` | `collaboration.DocumentComment` | Threaded document comments | `created_at` |
| `cv_notifications` | `notifications.Notification` | Internal notifications | `(recipient, is_read, -created_at)` |
| `cv_audit_logs` | `audit.AuditLog` | Compliance audit trail | `(category, -created_at)`, `(actor, -created_at)` |
| `cv_storage_quotas` | `storage.StorageQuota` | Per-user storage limits | `user_id` (1:1) |
| `cv_storage_usage` | `storage.StorageUsage` | Cached usage breakdown | `user_id` (1:1) |
| `cv_backup_records` | `backups.BackupRecord` | Local backup archive records | `status`, `-created_at` |
