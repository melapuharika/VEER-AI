# VEER AI — Phase 4 Document Data Model

**Alembic Revision:** `0005_medical_documents` (down revision: `0004_account_lifecycle_and_exports`)

## 1. Table: `medical_documents`

| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `UUID` | PK | Server-generated document identifier |
| `user_id` | `UUID` | FK → `users.id` (`ON DELETE CASCADE`), indexed | Strict owner isolation |
| `original_filename` | `VARCHAR(255)` | NOT NULL | Sanitized basename for display only (never used on disk) |
| `storage_key` | `VARCHAR(128)` | UNIQUE, NOT NULL | Server-generated `<user_uuid>/<doc_uuid>.<ext>` quarantined key |
| `content_type` | `VARCHAR(64)` | NOT NULL, CHECK `IN ('application/pdf','image/png','image/jpeg')` | Verified from magic bytes |
| `byte_size` | `INTEGER` | NOT NULL, CHECK `>= 1` | Actual received byte length |
| `sha256_hex` | `CHAR(64)` | NOT NULL | Integrity checksum of quarantined file bytes |
| `quarantine_status` | `VARCHAR(24)` | NOT NULL, CHECK `IN ('quarantined','clean','rejected')` | Defaults to `'quarantined'` (no AV daemon yet) |
| `ocr_status` | `VARCHAR(24)` | NOT NULL, CHECK `IN ('deferred','pending','completed','failed')` | Defaults to `'deferred'` under `DisabledOCRProvider` |
| `deleted_at` | `TIMESTAMPTZ` | NULL | Soft-deletion marker (bytes scrubbed immediately on DELETE) |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Timezone-aware UTC |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Timezone-aware UTC |

## 2. Indexes

- `ix_medical_documents_user_id` on `(user_id)`
- `ix_medical_documents_user_created` on `(user_id, created_at)` — supports deterministic owner-scoped listing ordered newest-first with `id.desc()` tie-breaker.
