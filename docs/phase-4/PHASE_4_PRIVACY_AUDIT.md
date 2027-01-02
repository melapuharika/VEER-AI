# VEER AI — Phase 4 Privacy Audit

## 1. Privacy-by-Design Controls Verified

- **Explicit opt-in consent:** Uploading documents is blocked (`403`) unless the user has actively granted `health_data_notice`; frontend never preselects it.
- **Data minimization in audit trails:** `document.*` audit events record only `document_id`, `content_type`, `byte_size`, `storage_backend`, `malware_status`, `quarantine_status`, `scanner_provider`, `ocr_status`, `ocr_provider`, `ocr_error_code`, and `attempt` — never filenames, document bytes, or extracted medical text.
- **Data minimization in list responses:** `GET /api/v1/documents` omits `ocr_extracted_text` and `storage_key`.
- **Owner-scoped OCR deduplication:** Cached OCR reuse checks `user_id == doc.user_id` strictly, preventing cross-user inference of whether another user uploaded the same document.
- **Deletion:** `DELETE /api/v1/documents/{id}` marks metadata deleted and immediately purges the underlying storage blob.
- **Zero browser persistence:** Documents and OCR outputs are never written to `localStorage` or `sessionStorage`.

## 2. Regulatory & Legal Boundary

VEER AI does **not** claim HIPAA, GDPR, DPDP, SOC 2, or ISO 27001 certification. Handling real patient records in production requires:
1. Formal legal/DPO privacy assessment and BAA/DPA agreements with cloud storage/compute vendors.
2. Verified malware scanning (`clamd`) and KMS-backed encrypted object storage (`S3_SSE_ALGORITHM=aws:kms`).
3. Backup retention/purge policies ensuring deleted blobs expire cleanly from backups and object versions.
4. Incident response, audit log export, and breach notification procedures.
