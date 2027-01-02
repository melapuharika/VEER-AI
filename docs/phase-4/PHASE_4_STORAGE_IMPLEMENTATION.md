# VEER AI — Phase 4 Storage Implementation

**Module:** `backend/app/services/document_storage.py`

## 1. Backends

| Backend | Class | Encryption Status | Verification Status |
| --- | --- | --- | --- |
| `local` (default) | `LocalQuarantinedStorage` | `encrypted_at_rest = False` (local dev directory outside web root, excluded in `.gitignore`) | **Automated-tested & live Uvicorn verified** |
| `s3` (AWS S3 / MinIO) | `S3CompatibleStorage` | `ServerSideEncryption` (`AES256` or `aws:kms` + `SSEKMSKeyId`), `ACL="private"`, TLS enforced in production | **Contract-tested via `FakeS3Client`**; live S3/MinIO **NOT configured / NOT yet verified** |

## 2. Security Controls

- **Key confinement:** `validate_storage_key` rejects empty strings, NUL bytes, backslashes, leading slashes, and `.`/`..` segments. `LocalQuarantinedStorage` additionally asserts `candidate.is_relative_to(root)`.
- **Server-generated keys:** `<user_uuid>/<doc_uuid>.<ext>` — user filenames are never used on disk or as S3 object keys.
- **SSRF & TLS checks (`config.py`):** Blocks metadata IPs (`169.254.169.254`, `metadata.google.internal`, `metadata.internal`), requires `https://` in production, forbids `S3_ALLOW_INSECURE_HTTP_DEV=true` in production, requires `S3_KMS_KEY_ID` when `aws:kms` is selected.
- **Bounded streaming reads:** `get(key, max_bytes)` enforces `max_bytes + 1` cap (`413` on overflow) on both local and S3 backends.
- **Safe error handling:** Storage errors return generic `503 storage_unavailable` without leaking bucket names, credentials, object keys, or internal URLs.
- **SSE vs. App-level encryption:** `S3CompatibleStorage` configures provider **server-side encryption** (SSE-S3 / SSE-KMS). True encryption-at-rest guarantees require verifying the target bucket policy, KMS key policy, and Block Public Access settings in production; **application-level envelope encryption** is not yet implemented.
- **Optional SDK:** `boto3` is loaded dynamically via `importlib.import_module("boto3")` only when `DOCUMENT_STORAGE_BACKEND=s3`, avoiding mandatory SDK bloat in local dev mode.
