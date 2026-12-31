# VEER AI — Phase 4 Migration Report

**Sequential Alembic Chain:** `0001_initial_foundation` → `0002_user_preferences` → `0003_verification_tokens` → `0004_account_lifecycle_and_exports` → `0005_medical_documents` → `0006_document_processing_state`

## 1. Phase 4 Revisions

| Revision | Down Revision | Summary |
| --- | --- | --- |
| `0005_medical_documents` | `0004_account_lifecycle_and_exports` | Creates `medical_documents` table (FK `users.id` CASCADE, unique `storage_key`, CHECK constraints, UTC timestamps, `ix_medical_documents_user_created`). |
| `0006_document_processing_state` | `0005_medical_documents` | `batch_alter_table` adding `storage_backend`, `storage_encrypted`, `malware_status`, `malware_scanner`, `malware_scanned_at`, `ocr_provider`, `ocr_extracted_text`, `ocr_confidence`, `ocr_page_count`, `ocr_error_code`, `ocr_content_sha256`, `ocr_processed_at`, `processing_attempts`, `max_processing_attempts`, `processing_locked_at`, `processing_lock_owner`, widening `ocr_status` CHECK to include `processing`/`rejected`, and adding `ix_medical_documents_queue`. |

## 2. Executed Verification Evidence

- `test_migrations_0005_and_0006_upgrade_downgrade_upgrade`: **PASS** (`0004 → 0005 → 0006 → 0005 → 0004 → head` verified on SQLite).
- `live_p4_contract.py`: **PASS** (`alembic upgrade head`, `downgrade base`, `upgrade head` across `0001 → 0006`).
- **PostgreSQL 16 execution:** **Pending (external limitation)** — Docker Desktop, WSL, and PostgreSQL 16 are not installed locally; `.github/workflows/ci.yml` executes full upgrade/downgrade/upgrade on `postgres:16-alpine`.
