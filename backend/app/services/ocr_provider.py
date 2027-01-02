"""OCR provider boundary with fail-closed default and optional Tesseract CLI adapter.

Security invariants:
- Never executes shell commands (shell=False, explicit argv array).
- Inspects image dimensions and PDF page counts in pure stdlib before invoking OCR.
- Sanitizes extracted text and never logs OCR contents or sensitive stderr output.
- Default DisabledOCRProvider never fabricates OCR text or calls paid APIs.
"""

from __future__ import annotations

import re
import shutil
import struct
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)

OCRStatusLiteral = Literal["deferred", "pending", "processing", "completed", "failed", "rejected"]

_LANG_PATTERN = re.compile(r"^[a-z]{3}(?:\+[a-z]{3})*$")
_PDF_PAGE_PATTERN = re.compile(rb"/Type\s*/Page(?!s)\b")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass(frozen=True)
class OCRResult:
    status: OCRStatusLiteral
    provider: str
    extracted_text: str | None
    confidence: float | None
    page_count: int | None
    error_code: str | None
    message: str


class OCRProvider(Protocol):
    name: str

    def extract_text(self, *, content_type: str, data: bytes) -> OCRResult: ...


def sanitize_ocr_text(raw_text: str, *, max_bytes: int) -> str:
    """Strip unsafe control characters and bound UTF-8 size without splitting code points."""
    cleaned = _CONTROL_CHARS_RE.sub("", raw_text).strip()
    encoded = cleaned.encode("utf-8")
    if len(encoded) <= max_bytes:
        return cleaned
    return encoded[:max_bytes].decode("utf-8", errors="ignore").strip()


def inspect_png_dimensions(data: bytes) -> tuple[int, int] | None:
    """Parse PNG IHDR width/height safely without decoding pixel buffers."""
    if len(data) < 24 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    if data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return int(width), int(height)


def inspect_jpeg_dimensions(data: bytes) -> tuple[int, int] | None:
    """Walk JPEG segment headers to extract SOF dimensions without full decoding."""
    if len(data) < 4 or not data.startswith(b"\xff\xd8"):
        return None
    idx = 2
    sof_markers = {0xC0, 0xC1, 0xC2, 0xC3}
    while idx + 4 <= len(data):
        if data[idx] != 0xFF:
            idx += 1
            continue
        while idx < len(data) and data[idx] == 0xFF:
            idx += 1
        if idx >= len(data):
            return None
        marker = data[idx]
        idx += 1
        if marker in {0xD8, 0xD9, 0x01} or 0xD0 <= marker <= 0xD7:
            continue
        if idx + 2 > len(data):
            return None
        seg_len = struct.unpack(">H", data[idx : idx + 2])[0]
        if seg_len < 2 or idx + seg_len > len(data):
            return None
        if marker in sof_markers and seg_len >= 7:
            height, width = struct.unpack(">HH", data[idx + 3 : idx + 7])
            return int(width), int(height)
        idx += seg_len
    return None


def estimate_pdf_page_count(data: bytes) -> int:
    """Conservative pure-stdlib page marker count to guard against excessive PDF sizes."""
    return len(_PDF_PAGE_PATTERN.findall(data))


class DisabledOCRProvider:
    """Default safe OCR boundary until a real OCR engine is explicitly configured."""

    name = "disabled"

    def extract_text(self, *, content_type: str, data: bytes) -> OCRResult:
        _ = (content_type, data)
        return OCRResult(
            status="deferred",
            provider=self.name,
            extracted_text=None,
            confidence=None,
            page_count=None,
            error_code=None,
            message="OCR processing is not enabled on this server.",
        )


class TesseractOCRProvider:
    """Optional open-source Tesseract CLI OCR adapter with strict resource limits."""

    name = "tesseract"

    def __init__(
        self,
        *,
        binary_path: str = "tesseract",
        languages: str = "eng",
        timeout_seconds: float = 20.0,
        max_pages: int = 20,
        max_image_pixels: int = 25_000_000,
        max_text_bytes: int = 200_000,
    ) -> None:
        if not _LANG_PATTERN.match(languages):
            raise ValueError("Invalid OCR language spec; expected ISO-639-2 codes like 'eng+hin'.")
        self._binary_path = binary_path
        self._languages = languages
        self._timeout_seconds = timeout_seconds
        self._max_pages = max_pages
        self._max_image_pixels = max_image_pixels
        self._max_text_bytes = max_text_bytes

    def _resolve_binary(self) -> str | None:
        candidate = Path(self._binary_path)
        if candidate.is_absolute() and candidate.is_file():
            return str(candidate)
        return shutil.which(self._binary_path)

    def _list_installed_languages(self, binary: str) -> set[str] | None:
        try:
            proc = subprocess.run(  # noqa: S603
                [binary, "--list-langs"],
                shell=False,
                capture_output=True,
                text=True,
                timeout=min(self._timeout_seconds, 10.0),
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        if proc.returncode != 0:
            return None
        langs: set[str] = set()
        for line in proc.stdout.splitlines():
            token = line.strip().lower()
            if re.fullmatch(r"[a-z_]{3,16}", token):
                langs.add(token)
        return langs

    def _validate_image_limits(self, *, content_type: str, data: bytes) -> str | None:
        dims = (
            inspect_png_dimensions(data)
            if content_type == "image/png"
            else inspect_jpeg_dimensions(data)
            if content_type == "image/jpeg"
            else None
        )
        if dims is None:
            return "corrupted_image_header"
        width, height = dims
        if width <= 0 or height <= 0 or (width * height) > self._max_image_pixels:
            return "image_pixel_limit_exceeded"
        return None

    def extract_text(self, *, content_type: str, data: bytes) -> OCRResult:
        if content_type not in {"application/pdf", "image/png", "image/jpeg"}:
            return OCRResult(
                status="rejected",
                provider=self.name,
                extracted_text=None,
                confidence=None,
                page_count=None,
                error_code="unsupported_content_type",
                message="Unsupported content type for OCR.",
            )

        binary = self._resolve_binary()
        if binary is None:
            return OCRResult(
                status="failed",
                provider=self.name,
                extracted_text=None,
                confidence=None,
                page_count=None,
                error_code="ocr_binary_missing",
                message="Tesseract binary is not installed on this server.",
            )

        installed = self._list_installed_languages(binary)
        requested = self._languages.split("+")
        if installed is not None and any(lang not in installed for lang in requested):
            return OCRResult(
                status="failed",
                provider=self.name,
                extracted_text=None,
                confidence=None,
                page_count=None,
                error_code="ocr_language_missing",
                message="One or more requested OCR language packs are not installed.",
            )

        if content_type == "application/pdf":
            page_count = estimate_pdf_page_count(data)
            if page_count > self._max_pages:
                return OCRResult(
                    status="rejected",
                    provider=self.name,
                    extracted_text=None,
                    confidence=None,
                    page_count=page_count,
                    error_code="pdf_page_limit_exceeded",
                    message="PDF exceeds maximum permitted page count for OCR.",
                )
            return self._extract_pdf_with_pdftoppm(binary=binary, data=data, page_count=page_count)

        limit_err = self._validate_image_limits(content_type=content_type, data=data)
        if limit_err is not None:
            return OCRResult(
                status="rejected",
                provider=self.name,
                extracted_text=None,
                confidence=None,
                page_count=None,
                error_code=limit_err,
                message="Image rejected by OCR safety validation.",
            )

        suffix = ".png" if content_type == "image/png" else ".jpg"
        return self._run_tesseract_on_file(binary=binary, data=data, suffix=suffix, page_count=1)

    def _extract_pdf_with_pdftoppm(self, *, binary: str, data: bytes, page_count: int) -> OCRResult:
        pdftoppm = shutil.which("pdftoppm")
        if pdftoppm is None:
            return OCRResult(
                status="failed",
                provider=self.name,
                extracted_text=None,
                confidence=None,
                page_count=page_count or None,
                error_code="pdf_rasterizer_missing",
                message="PDF OCR requires pdftoppm (Poppler) to rasterize pages safely.",
            )

        with tempfile.TemporaryDirectory(prefix="veer_ocr_pdf_") as tmp:
            tmp_dir = Path(tmp)
            pdf_path = tmp_dir / "input.pdf"
            pdf_path.write_bytes(data)
            out_prefix = tmp_dir / "page"
            try:
                proc = subprocess.run(  # noqa: S603
                    [
                        pdftoppm,
                        "-png",
                        "-r",
                        "150",
                        "-f",
                        "1",
                        "-l",
                        str(self._max_pages),
                        str(pdf_path),
                        str(out_prefix),
                    ],
                    shell=False,
                    capture_output=True,
                    timeout=self._timeout_seconds,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                return OCRResult(
                    status="failed",
                    provider=self.name,
                    extracted_text=None,
                    confidence=None,
                    page_count=page_count or None,
                    error_code="ocr_timeout",
                    message="PDF rasterization exceeded timeout.",
                )
            except OSError:
                return OCRResult(
                    status="failed",
                    provider=self.name,
                    extracted_text=None,
                    confidence=None,
                    page_count=page_count or None,
                    error_code="ocr_execution_error",
                    message="Unable to invoke PDF rasterizer.",
                )

            if proc.returncode != 0:
                return OCRResult(
                    status="failed",
                    provider=self.name,
                    extracted_text=None,
                    confidence=None,
                    page_count=page_count or None,
                    error_code="corrupted_pdf",
                    message="PDF could not be rasterized for OCR.",
                )

            pages = sorted(tmp_dir.glob("page-*.png"))
            if not pages:
                return OCRResult(
                    status="failed",
                    provider=self.name,
                    extracted_text=None,
                    confidence=None,
                    page_count=0,
                    error_code="no_renderable_pages",
                    message="No renderable pages were extracted from the PDF.",
                )
            if len(pages) > self._max_pages:
                return OCRResult(
                    status="rejected",
                    provider=self.name,
                    extracted_text=None,
                    confidence=None,
                    page_count=len(pages),
                    error_code="pdf_page_limit_exceeded",
                    message="Rendered PDF exceeded maximum page count.",
                )

            chunks: list[str] = []
            for page_path in pages:
                page_data = page_path.read_bytes()
                limit_err = self._validate_image_limits(content_type="image/png", data=page_data)
                if limit_err is not None:
                    return OCRResult(
                        status="rejected",
                        provider=self.name,
                        extracted_text=None,
                        confidence=None,
                        page_count=len(pages),
                        error_code=limit_err,
                        message="Rasterized PDF page exceeded OCR image limits.",
                    )
                res = self._run_tesseract_on_file(
                    binary=binary, data=page_data, suffix=".png", page_count=len(pages)
                )
                if res.status != "completed":
                    return res
                if res.extracted_text:
                    chunks.append(res.extracted_text)

            combined = sanitize_ocr_text("\n\n".join(chunks), max_bytes=self._max_text_bytes)
            logger.info("ocr_completed", provider=self.name, page_count=len(pages))
            return OCRResult(
                status="completed",
                provider=self.name,
                extracted_text=combined,
                confidence=None,
                page_count=len(pages),
                error_code=None,
                message="OCR completed (verify text against original document).",
            )

    def _run_tesseract_on_file(
        self, *, binary: str, data: bytes, suffix: str, page_count: int
    ) -> OCRResult:
        with tempfile.TemporaryDirectory(prefix="veer_ocr_") as tmp:
            input_path = Path(tmp) / f"input{suffix}"
            input_path.write_bytes(data)
            try:
                proc = subprocess.run(  # noqa: S603
                    [
                        binary,
                        str(input_path),
                        "stdout",
                        "-l",
                        self._languages,
                        "--psm",
                        "3",
                    ],
                    shell=False,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=self._timeout_seconds,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                return OCRResult(
                    status="failed",
                    provider=self.name,
                    extracted_text=None,
                    confidence=None,
                    page_count=page_count,
                    error_code="ocr_timeout",
                    message="OCR execution exceeded timeout.",
                )
            except OSError:
                return OCRResult(
                    status="failed",
                    provider=self.name,
                    extracted_text=None,
                    confidence=None,
                    page_count=page_count,
                    error_code="ocr_execution_error",
                    message="Unable to invoke OCR engine.",
                )

            if proc.returncode != 0:
                logger.warning("ocr_engine_nonzero_exit", provider=self.name)
                return OCRResult(
                    status="failed",
                    provider=self.name,
                    extracted_text=None,
                    confidence=None,
                    page_count=page_count,
                    error_code="ocr_engine_error",
                    message="OCR engine failed to process document.",
                )

            text = sanitize_ocr_text(proc.stdout, max_bytes=self._max_text_bytes)
            logger.info("ocr_completed", provider=self.name, page_count=page_count)
            return OCRResult(
                status="completed",
                provider=self.name,
                extracted_text=text,
                confidence=None,
                page_count=page_count,
                error_code=None,
                message="OCR completed (verify text against original document).",
            )


def build_ocr_provider(settings: Settings) -> OCRProvider:
    if settings.ocr_provider_name == "tesseract":
        return TesseractOCRProvider(
            binary_path=settings.ocr_tesseract_binary,
            languages=settings.ocr_languages,
            timeout_seconds=settings.ocr_timeout_seconds,
            max_pages=settings.ocr_max_pages,
            max_image_pixels=settings.ocr_max_image_pixels,
            max_text_bytes=settings.ocr_max_text_bytes,
        )
    return DisabledOCRProvider()
