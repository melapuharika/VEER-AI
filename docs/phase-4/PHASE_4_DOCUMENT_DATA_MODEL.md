# VEER AI — Phase 4 Document Data Model

**Alembic Revisions:** `0005_medical_documents` + `0006_document_processing_state` (down revision: `0004_account_lifecycle_and_exports`)

## Table: `medical_documents`

| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `UUID` | PK | Server-generated ID |
| `user_id` | `UUID` | FK → `users.id` (`ON DELETE CASCADE`), indexed | Strict owner isolation |
| `original_filename` | `VARCHAR(255)` | NOT NULL | Sanitized display basename only |
| `storage_key` | `VARCHAR(128)` | UNIQUE, NOT NULL | `<user_uuid>/<doc_uuid>.<ext>` (never exposed in API) |
| `storage_backend` | `VARCHAR(16)` | NOT NULL, CHECK `IN ('local','s3')` | Storage provider used for blob |
| `storage_encrypted` | `BOOLEAN` | NOT NULL, default `false` | True only when SSE-configured S3 backend wrote object |
| `content_type` | `VARCHAR(64)` | NOT NULL, CHECK `IN ('application/pdf','image/png','image/jpeg')` | Verified magic-byte MIME |
| `byte_size` | `INTEGER` | NOT NULL, CHECK `>= 1` | Actual payload length |
| `sha256_hex` | `CHAR(64)` | NOT NULL | SHA-256 content hash |
| `quarantine_status` | `VARCHAR(24)` | NOT NULL, CHECK `IN ('quarantined','clean','rejected')` | Download & OCR gate |
| `malware_status` | `VARCHAR(24)` | NOT NULL, CHECK `IN ('unscanned','scanning','clean','infected','scan_unavailable','scan_error')` | Fail-closed AV state |
| `malware_scanner` | `VARCHAR(64)` | NULL | Provider identifier (`disabled`/`clamd`/`clamscan`) |
| `malware_scanned_at` | `TIMESTAMPTZ` | NULL | UTC scan timestamp |
| `ocr_status` | `VARCHAR(24)` | NOT NULL, CHECK `IN ('deferred','pending','processing','completed','failed','rejected')` | OCR lifecycle state |
| `ocr_provider` | `VARCHAR(64)` | NULL | Provider identifier (`disabled`/`tesseract`) |
| `ocr_extracted_text` | `TEXT` | NULL | Sanitized owner-only text (omitted from list responses & logs) |
| `ocr_confidence` | `FLOAT` | NULL | Optional engine confidence |
| `ocr_page_count` | `INTEGER` | NULL | Parsed/rendered page count |
| `ocr_error_code` | `VARCHAR(64)` | NULL | Safe error code only |
| `ocr_content_sha256` | `CHAR(64)` | NULL | Owner-scoped deduplication hash |
| `ocr_processed_at` | `TIMESTAMPTZ` | NULL | UTC OCR completion timestamp |
| `processing_attempts` | `INTEGER` | NOT NULL, default `0`, CHECK `>= 0` | Bounded retry counter |
| `max_processing_attempts` | `INTEGER` | NOT NULL, default `3`, CHECK `>= 1` | Configurable retry cap |
| `processing_locked_at` | `TIMESTAMPTZ` | NULL | Atomic claim lease timestamp |
| `processing_lock_owner` | `VARCHAR(64)` | NULL | Worker claim owner token |
| `deleted_at` | `TIMESTAMPTZ` | NULL | Soft-delete marker (blob purged on DELETE) |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | NOT NULL | Timezone-aware UTC |

## Indexes

- `ix_medical_documents_user_id` on `(user_id)`
- `ix_medical_documents_user_created` on `(user_id, created_at)`
- `ix_medical_documents_queue` on `(deleted_at, quarantine_status, ocr_status, processing_attempts)`
