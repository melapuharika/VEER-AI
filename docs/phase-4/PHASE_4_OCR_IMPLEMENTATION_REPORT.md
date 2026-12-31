# VEER AI — Phase 4 OCR Implementation Report

**Module:** `backend/app/services/ocr_provider.py`

## 1. Providers

| Provider | Status | Verification |
| --- | --- | --- |
| `DisabledOCRProvider` (default) | Fail-closed; returns `status="deferred"`, `extracted_text=None` | **Automated-tested & live Uvicorn verified** |
| `TesseractOCRProvider` (`OCR_PROVIDER_NAME=tesseract`) | Real `tesseract` CLI adapter (`shell=False`, isolated `TemporaryDirectory`, `--list-langs` check, optional `pdftoppm` for PDFs) | **Unit-tested via mocked subprocess & pure-stdlib parsers**; live Tesseract / Poppler binaries **NOT installed on this Windows host** |

## 2. Resource Exhaustion & Safety Defenses

- **Language validation:** `^[a-z]{3}(?:\+[a-z]{3})*$` prevents CLI option injection.
- **Image decompression bomb defense:** Pure-stdlib PNG `IHDR` and JPEG `SOF0..SOF3` dimension parsing rejects images exceeding `ocr_max_image_pixels` (25 MP default) *before* launching Tesseract.
- **PDF limits:** Conservative `/Type /Page` heuristic rejects PDFs exceeding `ocr_max_pages` (20 default); requires `pdftoppm` (returns `pdf_rasterizer_missing` if absent instead of faking text).
- **Output sanitization:** Strips NUL and dangerous control characters (`sanitize_ocr_text`) and bounds UTF-8 output (`ocr_max_text_bytes = 200_000`).
- **Privacy:** Extracted text is never logged, never returned inside `GET /documents` list responses, and only exposed via owner-scoped `GET /documents/{id}/ocr` alongside the mandatory `Unverified OCR output` attribution warning.

## 3. Host Installation Notes (Optional Opt-In)

On Windows: install Tesseract OCR (`choco install tesseract` or UB Mannheim installer) and Poppler (`pdftoppm`) on `PATH`, then set `OCR_PROVIDER_NAME=tesseract` and `OCR_LANGUAGES=eng` in `.env`.
