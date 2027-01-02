"""Unit tests for document magic-byte validation, sanitization, storage, and OCR boundary."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.core.exceptions import AppError, ValidationAppError
from app.services.document_storage import LocalQuarantinedStorage
from app.services.document_validation import (
    compute_sha256_hex,
    sanitize_display_filename,
    sniff_mime_type,
    validate_upload_bytes,
)
from app.services.ocr_provider import DisabledOCRProvider


@pytest.mark.unit
def test_magic_byte_sniffing_and_spoof_rejection() -> None:
    pdf_bytes = b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n"
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    jpeg_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF"

    assert sniff_mime_type(pdf_bytes) == "application/pdf"
    assert sniff_mime_type(png_bytes) == "image/png"
    assert sniff_mime_type(jpeg_bytes) == "image/jpeg"
    assert sniff_mime_type(b"MZ\x90\x00not-a-pdf") is None

    validated = validate_upload_bytes(
        data=pdf_bytes,
        declared_content_type="application/pdf; charset=binary",
        raw_filename="../../secrets/lab report(1).pdf",
        max_bytes=1024,
    )
    assert validated.content_type == "application/pdf"
    assert validated.extension == "pdf"
    assert validated.original_filename == "lab report_1_.pdf"
    assert validated.sha256_hex == compute_sha256_hex(pdf_bytes)

    with pytest.raises(AppError) as exc_info:
        validate_upload_bytes(
            data=b"<html><script>alert(1)</script></html>",
            declared_content_type="application/pdf",
            raw_filename="spoofed.pdf",
            max_bytes=1024,
        )
    assert exc_info.value.status_code == 415

    with pytest.raises(AppError) as unsupported_exc:
        validate_upload_bytes(
            data=b"plain text",
            declared_content_type="text/html",
            raw_filename="page.html",
            max_bytes=1024,
        )
    assert unsupported_exc.value.status_code == 415

    with pytest.raises(ValidationAppError):
        validate_upload_bytes(
            data=b"",
            declared_content_type="application/pdf",
            raw_filename="empty.pdf",
            max_bytes=1024,
        )

    with pytest.raises(AppError) as big_exc:
        validate_upload_bytes(
            data=pdf_bytes + b"0" * 100,
            declared_content_type="application/pdf",
            raw_filename="big.pdf",
            max_bytes=32,
        )
    assert big_exc.value.status_code == 413


@pytest.mark.unit
def test_filename_sanitization_and_storage_path_confinement(tmp_path: Path) -> None:
    assert sanitize_display_filename("..\\..\\windows\\lab\x00.png", "png") == "lab.png"
    assert sanitize_display_filename("///", "pdf") == "document.pdf"
    assert sanitize_display_filename(None, "jpg") == "document.jpg"

    storage = LocalQuarantinedStorage(tmp_path / "quarantine")
    valid_key = "user-1/doc-1.pdf"
    storage.put(key=valid_key, data=b"%PDF-1.7 test")
    assert storage.exists(key=valid_key) is True
    storage.delete(key=valid_key)
    assert storage.exists(key=valid_key) is False

    for bad_key in ("../escape.pdf", "a/../../escape.pdf", "/abs.pdf", "a\\b.pdf", "a\x00b.pdf"):
        with pytest.raises(ValueError):
            storage.put(key=bad_key, data=b"evil")


@pytest.mark.unit
def test_disabled_ocr_provider_fails_closed() -> None:
    provider = DisabledOCRProvider()
    res = provider.extract_text(content_type="application/pdf", data=b"%PDF-1.4")
    assert res.status == "deferred"
    assert res.provider == "disabled"
    assert res.extracted_text is None
    assert res.confidence is None
