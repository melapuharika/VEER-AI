# VEER AI — Phase 4 Privacy & Retention Policy Design

## 1. Data Minimization & Consent

- **Explicit Opt-In Consent Gate:** Users must actively grant `health_data_notice` (`POST /api/v1/users/me/consents`) before uploading any document; preselection is never permitted.
- **Display Filename Minimization:** `original_filename` is stripped of directory segments and control characters and is excluded from audit event metadata and structured logs.
- **No Raw Bytes in Audit/DB Metadata:** SHA-256 checksums, MIME types, and byte counts are stored without logging medical content.

## 2. Deletion Semantics

- `DELETE /api/v1/documents/{doc_id}` immediately deletes the quarantined file blob via `DocumentStorage.delete(storage_key)`, sets `deleted_at` (soft-delete tombstone), and emits `document.deleted` audit metadata (`document_id` only).
- Subsequent `GET` / `DELETE` against a deleted document returns `404 Not Found`.

## 3. Compliance Boundary

- No HIPAA, GDPR, SOC 2, or ISO 27001 certification is claimed. Production deployment for real patient health data requires legal/privacy review, encrypted-at-rest storage (KMS), BAA-covered infrastructure, retention schedules, and malware scanning before leaving `quarantined` status.
