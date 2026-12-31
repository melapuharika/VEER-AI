"""Unit tests for Task 4.2 OCR provider safety limits and Tesseract CLI adapter."""

from __future__ import annotations

import struct
import subprocess
from pathlib import Path
from typing import Any

import pytest
from app.services.ocr_provider import (
    DisabledOCRProvider,
    TesseractOCRProvider,
    estimate_pdf_page_count,
    inspect_jpeg_dimensions,
    inspect_png_dimensions,
    sanitize_ocr_text,
)


def _make_png_header(width: int, height: int) -> bytes:
    return (
        b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", width, height)
    )


def _make_jpeg_sof0(width: int, height: int) -> bytes:
    # SOI + SOF0 marker (length 11: 2 len + 1 precision + 2 H + 2 W + 1 comp + 3 params)
    return (
        b"\xff\xd8\xff\xc0"
        + struct.pack(">H", 11)
        + b"\x08"
        + struct.pack(">HH", height, width)
        + b"\x01\x01\x11\x00"
    )


@pytest.mark.unit
def test_disabled_ocr_and_pure_stdlib_validators() -> None:
    res = DisabledOCRProvider().extract_text(content_type="application/pdf", data=b"%PDF-1.7")
    assert res.status == "deferred"
    assert res.extracted_text is None

    assert inspect_png_dimensions(_make_png_header(800, 600)) == (800, 600)
    assert inspect_png_dimensions(b"not-a-png") is None
    assert inspect_jpeg_dimensions(_make_jpeg_sof0(1024, 768)) == (1024, 768)
    assert inspect_jpeg_dimensions(b"\xff\xd8\xff\xd9") is None

    pdf_two_pages = b"%PDF-1.7\n/Type /Pages\n/Type /Page\n/Type /Page\n"
    assert estimate_pdf_page_count(pdf_two_pages) == 2

    sanitized = sanitize_ocr_text("Lab\x00 Result\x07: 4.2 mg/dL\n", max_bytes=20)
    assert "\x00" not in sanitized and "\x07" not in sanitized
    assert len(sanitized.encode("utf-8")) <= 20

    with pytest.raises(ValueError):
        TesseractOCRProvider(languages="eng;rm -rf /")

    # Telugu + English ISO-639-2 multi-language spec is accepted cleanly.
    tel_provider = TesseractOCRProvider(languages="eng+tel")
    assert tel_provider.name == "tesseract"


@pytest.mark.unit
def test_tesseract_missing_binary_and_missing_language(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = TesseractOCRProvider(binary_path="tesseract", languages="eng+hin")
    monkeypatch.setattr("app.services.ocr_provider.shutil.which", lambda _name: None)
    missing = provider.extract_text(content_type="image/png", data=_make_png_header(100, 100))
    assert missing.status == "failed"
    assert missing.error_code == "ocr_binary_missing"

    monkeypatch.setattr(
        "app.services.ocr_provider.shutil.which",
        lambda name: "/usr/bin/tesseract" if name == "tesseract" else None,
    )

    def _langs_only_eng(*_args: Any, **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            args=[], returncode=0, stdout="List of available languages:\neng\n", stderr=""
        )

    monkeypatch.setattr("app.services.ocr_provider.subprocess.run", _langs_only_eng)
    missing_lang = provider.extract_text(content_type="image/png", data=_make_png_header(100, 100))
    assert missing_lang.status == "failed"
    assert missing_lang.error_code == "ocr_language_missing"


@pytest.mark.unit
def test_tesseract_resource_limits_timeout_and_success(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = TesseractOCRProvider(
        languages="eng",
        max_image_pixels=10_000,
        max_pages=2,
        timeout_seconds=5.0,
    )
    monkeypatch.setattr(
        "app.services.ocr_provider.shutil.which",
        lambda name: f"/usr/bin/{name}" if name == "tesseract" else None,
    )

    def _fake_run(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        assert kwargs.get("shell") is False
        if "--list-langs" in argv:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="eng\n", stderr="")
        return subprocess.CompletedProcess(
            args=argv, returncode=0, stdout="Patient Report\x00\nWBC: 6.1", stderr=""
        )

    monkeypatch.setattr("app.services.ocr_provider.subprocess.run", _fake_run)

    # Unsupported MIME
    bad_mime = provider.extract_text(content_type="text/html", data=b"<html>")
    assert bad_mime.status == "rejected" and bad_mime.error_code == "unsupported_content_type"

    # Decompression bomb rejected before invoking tesseract
    bomb = provider.extract_text(content_type="image/png", data=_make_png_header(10_000, 10_000))
    assert bomb.status == "rejected" and bomb.error_code == "image_pixel_limit_exceeded"

    # Corrupted image header rejected
    corrupt = provider.extract_text(content_type="image/png", data=b"\x89PNG-broken")
    assert corrupt.status == "rejected" and corrupt.error_code == "corrupted_image_header"

    # Excessive PDF pages rejected
    big_pdf = b"%PDF-1.7\n" + (b"/Type /Page\n" * 5)
    too_many = provider.extract_text(content_type="application/pdf", data=big_pdf)
    assert too_many.status == "rejected" and too_many.error_code == "pdf_page_limit_exceeded"

    # PDF rasterizer missing
    no_poppler = provider.extract_text(
        content_type="application/pdf", data=b"%PDF-1.7\n/Type /Page\n"
    )
    assert no_poppler.status == "failed" and no_poppler.error_code == "pdf_rasterizer_missing"

    # Valid PNG succeeds and strips control characters
    ok = provider.extract_text(content_type="image/png", data=_make_png_header(50, 50))
    assert ok.status == "completed"
    assert ok.extracted_text == "Patient Report\nWBC: 6.1"
    assert ok.page_count == 1

    # Timeout handled cleanly
    def _timeout_run(argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        if "--list-langs" in argv:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="eng\n", stderr="")
        raise subprocess.TimeoutExpired(cmd=argv, timeout=5.0)

    monkeypatch.setattr("app.services.ocr_provider.subprocess.run", _timeout_run)
    timed_out = provider.extract_text(content_type="image/png", data=_make_png_header(50, 50))
    assert timed_out.status == "failed" and timed_out.error_code == "ocr_timeout"


@pytest.mark.unit
def test_tesseract_pdf_multipage_with_mocked_pdftoppm(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = TesseractOCRProvider(languages="eng", max_pages=3, max_image_pixels=100_000)
    monkeypatch.setattr(
        "app.services.ocr_provider.shutil.which",
        lambda name: f"/usr/bin/{name}" if name in {"tesseract", "pdftoppm"} else None,
    )

    def _fake_run(argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        if "--list-langs" in argv:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="eng\n", stderr="")
        if "pdftoppm" in argv[0]:
            out_prefix = Path(argv[-1])
            (out_prefix.parent / "page-1.png").write_bytes(_make_png_header(100, 100))
            (out_prefix.parent / "page-2.png").write_bytes(_make_png_header(100, 100))
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(args=argv, returncode=0, stdout="Page text", stderr="")

    monkeypatch.setattr("app.services.ocr_provider.subprocess.run", _fake_run)
    res = provider.extract_text(
        content_type="application/pdf", data=b"%PDF-1.7\n/Type /Page\n/Type /Page\n"
    )
    assert res.status == "completed"
    assert res.page_count == 2
    assert res.extracted_text == "Page text\n\nPage text"
