# VEER AI — Phase 4 Implementation Plan

| Task | Scope | Implementation Status | Runtime Verification Status |
| --- | --- | --- | --- |
| **Task 4.1** | `medical_documents` model + migration `0005`, magic-byte validator, `LocalQuarantinedStorage`, fail-closed `DisabledOCRProvider`, consent-gated `/api/v1/documents` APIs | **Implemented** | **Automated-tested & live Uvicorn verified (SQLite); PG 16 pending** |
| **Task 4.2** | `TesseractOCRProvider` (`shell=False`, PNG/JPEG/PDF limits, `--list-langs`, output sanitization) + `GET /documents/{id}/ocr` + migration `0006` | **Implemented** | **Unit/integration tested via mocks; live Tesseract/Poppler NOT installed on host** |
| **Task 4.3** | `ClamAVDaemonScanner` (native `zINSTREAM` TCP), `ClamScanCLIScanner`, `DisabledMalwareScanner`, atomic-lease `DocumentProcessingWorker`, `BoundedInMemoryJobQueue`, `POST /documents/{id}/process` | **Implemented** | **Protocol-tested via loopback TCP stub + mocks; live `clamd`/`clamscan` NOT installed on host** |
| **Task 4.4** | `S3CompatibleStorage` (dynamic `boto3`, private ACL, `AES256`/`aws:kms`, SSRF/TLS config checks, bounded streaming) + `GET /documents/{id}/download` gate | **Implemented** | **Contract-tested via `FakeS3Client`; live AWS S3/MinIO NOT configured** |
| **Task 4.5** | Connect `DocumentsPage` to real `/api/v1/documents*` APIs (capabilities strip, consent gate, upload, quarantine badges, gated download, OCR attribution dialog, retry, delete dialog) | **Implemented** | **Vitest (30/30) & Playwright + axe-core (mocked API)** |
