# VEER AI — Phase 4 Performance Report

**Date:** 2026-12-31  
**Build Tool:** Vite 6.4.6 (`tsc -b && vite build`)

## 1. Streaming & Backend Resource Guardrails

- **Upload streaming:** `POST /api/v1/documents` streams chunks from `request.stream()` and aborts immediately with `413` the moment `len(buffer) > document_max_upload_bytes` (10 MB default), avoiding unbounded memory buffering.
- **Storage read streaming:** `S3CompatibleStorage.get` reads in 64 KiB chunks bounded by `max_bytes + 1`.
- **ClamAV framing:** `ClamAVDaemonScanner` streams 64 KiB `zINSTREAM` chunks and caps daemon responses at 4 KiB.
- **OCR limits:** `ocr_max_pages = 20`, `ocr_max_image_pixels = 25_000_000`, `ocr_max_text_bytes = 200_000`, `ocr_timeout_seconds = 20.0`.
- **Worker bounded retries & index:** `max_processing_attempts = 3`, composite index `ix_medical_documents_queue (deleted_at, quarantine_status, ocr_status, processing_attempts)`.
- **OCR deduplication:** Reuses completed OCR text for identical `(user_id, sha256_hex)` avoiding redundant engine runs.

## 2. Production Frontend Bundle Sizes (Actual Build)

| Chunk | Size | Gzip |
| --- | --- | --- |
| `dist/index.html` | `0.76 kB` | `0.40 kB` |
| `dist/assets/index-x4hTmHt9.css` | `44.36 kB` | `8.83 kB` |
| `dist/assets/index-CvXhwpxM.js` | `405.09 kB` | `123.75 kB` |
| `dist/assets/DocumentsPage-CZ25wslG.js` (lazy) | `17.02 kB` | `5.59 kB` |
| `dist/assets/SettingsPage-CpQ8B--w.js` (lazy) | `15.40 kB` | `5.08 kB` |
| `dist/assets/DashboardPage-eMEee5H7.js` (lazy) | `14.26 kB` | `3.84 kB` |
| `dist/assets/PrivacyConsentsPage-D5DmOBVr.js` (lazy) | `11.40 kB` | `4.09 kB` |

## 3. Chromium Baseline Timings (Local Preview, Mocked API)

| Route | TTFB | DCL | FCP | LCP | CLS | Requests | Transfer Bytes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `/` | `5.6 ms` | `210.2 ms` | `636 ms` | `636 ms` | `0` | `4` | `133,980` |
| `/login` | `4 ms` | `128.2 ms` | `192 ms` | `192 ms` | `0` | `6` | `137,276` |
| `/dashboard` | `5.3 ms` | `124.6 ms` | `160 ms` | `272 ms` | `0.0224` | `13` | `144,868` |

## 4. Limitations

- **Lighthouse CLI**, **live Tesseract OCR latency**, **live ClamAV throughput**, and **live S3/MinIO transfer throughput** were not measured locally because those binaries/services are unavailable on this host.
