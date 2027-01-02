# VEER AI — Phase 4 Architecture

**Layering:** Extends the VEER AI modular monolith (`app/api/v1/documents/`, `app/services/document_service.py`, `app/services/document_storage.py`, `app/services/ocr_provider.py`, `app/repositories/document_repo.py`, `app/models/document.py`, `app/schemas/document.py`).

## 1. Upload & Quarantine Request Flow

```mermaid
flowchart LR
    Client["Authenticated Client + CSRF"] --> Router["POST /api/v1/documents"]
    Router --> Consent["Require active health_data_notice"]
    Consent --> Validator["Magic-Byte & Size Validator"]
    Validator --> Storage["LocalQuarantinedStorage (UUID key, outside webroot)"]
    Storage --> Repo["DocumentRepository (metadata + SHA-256)"]
    Repo --> OCR["OCRProvider (DisabledOCRProvider -> deferred)"]
    OCR --> Audit["AuditService (doc_id, mime, byte_size only)"]
```

## 2. Key Architectural Boundaries

- **Storage Abstraction (`DocumentStorage`):** Decouples business logic from disk so Task 4.4 can swap in encrypted S3-compatible storage without modifying routers or services.
- **OCR Boundary (`OCRProvider`):** Mirrors Phase 1's `DisabledAIProvider` pattern — returns truthful `status="deferred"` until a real OCR engine is explicitly installed and enabled.
- **Metadata vs. Blob Separation:** PostgreSQL/SQLite stores immutable document metadata, SHA-256 integrity hash, ownership FK, and lifecycle state; raw document bytes live strictly inside quarantined storage outside any static web root.
- **Consent Gate:** Uploading health documents requires an active (`granted=True`) latest `health_data_notice` record on the user's append-only consent ledger.
