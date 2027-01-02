# VEER AI — Phase 4 Test Strategy

## 1. Task 4.1 Automated Test Matrix

| Category | Test Case | Expected Result |
| --- | --- | --- |
| Auth & Authz | Unauthenticated `POST / GET / DELETE /api/v1/documents*` | `401 Unauthorized` |
| Consent Gate | Upload without active `health_data_notice` consent | `403 Forbidden` (`consent_required`) |
| CSRF | Mutating upload/delete without valid `X-CSRF-Token` | `403 Forbidden` |
| File Validation | Spoofed `.pdf` containing EXE/HTML bytes | `415 Unsupported Media Type` |
| File Validation | Empty `0`-byte upload | `422 Unprocessable Entity` |
| File Validation | Oversize upload exceeding configured limit | `413 Content Too Large` |
| Path Traversal | Filename `../../evil/report.pdf` or `..\\..\\win.png` | Sanitized display name; UUID storage key strictly inside quarantine root |
| Storage Confinement | Direct `LocalQuarantinedStorage` call with `../escape` key | Raises `ValueError` |
| Happy Path | Valid PDF/PNG/JPEG upload with consent + CSRF | `201 Created`, `quarantine_status='quarantined'`, `ocr_status='deferred'`, SHA-256 verified |
| Isolation (IDOR) | User B attempts `GET` or `DELETE` on User A's document | `404 Not Found` |
| Deletion | Owner `DELETE` removes file blob on disk + hides doc from `GET` | `200 OK`; file deleted from quarantine root; subsequent `GET` returns `404` |
| Migration | `0004 → 0005 → 0004 → 0005` Alembic cycle | Clean reversible round-trip |
| Audit Hygiene | Inspect recorded `document.*` audit metadata | Zero filenames, zero raw bytes, zero extracted text |
| Regression | Full Phase 1–3 backend pytest + ruff + mypy | All pass with zero regressions |
