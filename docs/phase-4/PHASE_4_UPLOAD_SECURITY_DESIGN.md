# VEER AI — Phase 4 Upload Security Design

## 1. Threat Mitigations Implemented in Task 4.1

| Threat | Defense |
| --- | --- |
| Polyglot / spoofed file extensions (e.g. `.exe` renamed `.pdf`) | Inspect raw leading magic bytes: `%PDF-` (`application/pdf`), `\x89PNG\r\n\x1a\n` (`image/png`), `\xff\xd8\xff` (`image/jpeg`); reject mismatch with `415 Unsupported Media Type` |
| Path traversal (`../../etc/passwd`, null bytes, Windows backslashes) | Never pass user filename to filesystem; generate UUID `storage_key`; sanitize `original_filename` for display only; assert `resolved_path.is_relative_to(root_resolved)` inside `LocalQuarantinedStorage` |
| Denial of Service via huge uploads | Enforce `MAX_UPLOAD_BYTES` (`10 MB` default, streaming bounded read `+ 1` byte check -> `413 Content Too Large`) + dedicated upload rate limiter (`rate_limit_document_upload_per_minute`) |
| Empty / corrupt zero-byte upload | Reject `len(data) == 0` with `422 Unprocessable Entity` |
| Cross-user IDOR | Every `GET`/`DELETE` filters by `user_id == current_user.id` and returns `404 Not Found` for foreign or missing IDs |
| CSRF upload/delete abuse | `POST /api/v1/documents` and `DELETE /api/v1/documents/{doc_id}` require `require_csrf_for_session` |
| Public static serving / XSS via uploaded files | Files written strictly to isolated quarantine directory outside Nginx/Vite web roots; no download endpoint serves inline HTML/PDF before AV scan gate |
| PHI leakage in logs or audit rows | Audit metadata allowlists `document_id`, `content_type`, `byte_size`, `ocr_status` only — never filenames, file contents, or extracted text |
| Unconsented health document ingestion | Upload requires active latest `health_data_notice` consent (`granted=True`); otherwise returns `403 Forbidden` |

## 2. Planned Hardening (Task 4.3+)

- Malware scanning gate (`quarantine_status`: `quarantined` → `clean` / `rejected`) before any download or OCR execution.
- PDF structural sanitization & image re-encoding to strip embedded scripts/EXIF metadata prior to OCR.
