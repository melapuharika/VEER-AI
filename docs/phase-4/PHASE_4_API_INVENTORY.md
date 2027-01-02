# VEER AI — Phase 4 API Inventory

**Generated from:** Live FastAPI `app.openapi()["paths"]` on `feat/phase-4-document-intelligence`  
**Total Endpoints:** **35** (27 Phase 1–3 preserved + 8 Phase 4 `/api/v1/documents*`)

## Phase 4 Document Endpoints (`/api/v1/documents`)

| Method | Path | Auth | CSRF | Rate Limit | Behavior |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/v1/documents/capabilities` | Session | No | No | Returns non-sensitive backend capabilities (`storage_backend`, `storage_encrypted`, `malware_scanner_provider`, `malware_scan_required`, `ocr_provider`, `ocr_languages`, `max_upload_bytes`, `allowed_mime_types`). Zero bucket names, paths, hostnames, or secrets. |
| `POST` | `/api/v1/documents` | Session + `health_data_notice` | Session-bound + Origin | Yes (`document_upload`) | Streams raw binary body bounded at `document_max_upload_bytes + 1`, validates magic bytes (`PDF`/`PNG`/`JPEG`), stores in quarantine, runs fail-closed malware scan + optional OCR. Returns `201 DocumentResponse` (`storage_key` and `ocr_extracted_text` omitted). |
| `GET` | `/api/v1/documents` | Session | No | No | Paginated (`page >= 1`, `1 <= page_size <= 100`) active documents scoped strictly to `current_user.id`. |
| `GET` | `/api/v1/documents/{document_id}` | Session | No | No | Returns single document metadata (`404` on missing or foreign ID). |
| `POST` | `/api/v1/documents/{document_id}/process` | Session | Session-bound + Origin | Yes (`document_process`) | Bounded retry trigger (`409` on rejected, locked, or retry limit reached). |
| `GET` | `/api/v1/documents/{document_id}/download` | Session | No | No | Streams verified clean bytes (`attachment`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`). Returns `403` if quarantined/unscanned/rejected, `404` if foreign/missing. |
| `GET` | `/api/v1/documents/{document_id}/ocr` | Session | No | No | Returns owner-only sanitized OCR text with mandatory `attribution_notice`. Returns `403` if not clean, `404` if foreign/missing. |
| `DELETE` | `/api/v1/documents/{document_id}` | Session | Session-bound + Origin | No | Soft-deletes metadata record, logs sanitized `document.deleted`, and purges storage blob immediately. |

## Backward Compatibility

All **27** Phase 1–3 endpoints (`/api/v1/health`, `/ready`, `/auth/*`, `/users/me*`) remain completely unchanged in path, contract, and status code.
