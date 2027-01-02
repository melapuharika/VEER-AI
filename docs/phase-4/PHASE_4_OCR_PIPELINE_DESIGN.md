# VEER AI — Phase 4 OCR Pipeline Design

## 1. Fail-Closed Boundary (`OCRProvider`)

Phase 4 Task 4.1 defines an explicit provider-independent protocol in `backend/app/services/ocr_provider.py`:

```python
class OCRProvider(Protocol):
    name: str
    def extract_text(self, *, content_type: str, data: bytes) -> OCRResult: ...
```

Default runtime implementation: **`DisabledOCRProvider`**:
- `name = "disabled"`
- Returns `OCRResult(status="deferred", provider="disabled", extracted_text=None, confidence=None, message="OCR processing is not enabled on this server.")`
- Never calls paid external APIs, never fabricates extracted text, and never pretends OCR succeeded.

## 2. Planned Future Pipeline (Tasks 4.2–4.3)

1. Verify `quarantine_status == 'clean'` (post-AV scan).
2. Enqueue document ID (never raw bytes) onto background worker.
3. Strip EXIF/metadata and normalize PDF pages to bounded-DPI raster images.
4. Execute configured OCR engine (e.g., local Tesseract / open-source vision model on dedicated infrastructure).
5. Persist extracted text separately with page numbers, confidence scores, and explicit `"Unverified OCR — verify against original document"` attribution banner.
