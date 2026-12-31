# VEER AI — Phase 4 Scope & Acceptance Criteria

**Branch:** `feat/phase-4-document-intelligence`  
**Base Commit (Accepted Phase 3):** `a17462ea9fac4c859ad196b61e23600aa4ba0497`  
**Date:** 2026-12-31

## 1. Mission

Build the secure, privacy-by-design **medical document ingestion, quarantined storage, metadata persistence, and fail-closed OCR pipeline boundary** for VEER AI without enabling fake extraction, unverified OCR accuracy, paid external APIs, or Phase 5 AI inference.

## 2. In-Scope (Phase 4)

- **Task 4.1 (Implemented immediately):**
  - Magic-byte file validation (PDF, PNG, JPEG only), extension/MIME cross-check, strict size cap (`10 MB` default), SHA-256 content hash, filename sanitization.
  - `MedicalDocument` ORM model + reversible Alembic migration `0005_medical_documents`.
  - Quarantined `DocumentStorage` protocol + `LocalQuarantinedStorage` writing outside web roots with path-confinement enforcement (`resolve().is_relative_to(...)`).
  - Fail-closed `OCRProvider` / `DisabledOCRProvider` boundary (`ocr_status = 'deferred'`, zero fabricated OCR text or medical entities).
  - Ownership-enforced REST endpoints: `POST /api/v1/documents`, `GET /api/v1/documents`, `GET /api/v1/documents/{doc_id}`, `DELETE /api/v1/documents/{doc_id}` (consent check requiring latest `health_data_notice = True`, CSRF on mutations, rate limiting, sanitized audit events).
  - Comprehensive unit, integration, and security tests (spoofed extension, path traversal, oversize, missing consent, cross-user `404`, unauthenticated `401`, migration `0005` cycle).
- **Task 4.2 (Planned):** Real opt-in OCR adapter (e.g., local Tesseract or approved isolated worker) with confidence metadata and review warnings.
- **Task 4.3 (Planned):** Asynchronous background processing queue & virus/malware scanning hook (`clamd` / quarantine release gate).
- **Task 4.4 (Planned):** S3-compatible encrypted object storage adapter (SSE-KMS / presigned private downloads).
- **Task 4.5 (Planned):** Connect `DocumentsPage` frontend upload/list/delete UI to `/api/v1/documents`.

## 3. Strictly Out-of-Scope

- Phase 5: Live Nebius Token Factory inference, NVIDIA open-source model execution, RAG indexing, medical summarization, or diagnostic claims.
- Fabricated OCR text, synthetic lab extractions, or mock medical records.

## 4. Acceptance Criteria (Task 4.1)

- Zero regression across Phase 1–3 backend tests (`70+` existing tests).
- Uploads rejected unless `health_data_notice` consent is actively granted, magic bytes match declared MIME, and payload fits configured byte cap.
- Storage keys are server-generated UUID paths; user-supplied filenames are never used on disk.
- Cross-user document read/delete returns `404 Not Found`.
- Extracted medical text and raw file bytes are never written to logs or audit metadata.
