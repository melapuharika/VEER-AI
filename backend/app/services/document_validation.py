"""File signature validation, size enforcement, and filename sanitization."""

from __future__ import annotations

import hashlib
import ntpath
import posixpath
import re
from dataclasses import dataclass

from app.core.exceptions import AppError, ValidationAppError

_PDF_MAGIC = b"%PDF-"
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_JPEG_MAGIC = b"\xff\xd8\xff"

_MIME_TO_EXT: dict[str, str] = {
    "application/pdf": "pdf",
    "image/png": "png",
    "image/jpeg": "jpg",
}

_UNSAFE_CHARS_RE = re.compile(r"[^A-Za-z0-9._ -]+")


@dataclass(frozen=True)
class ValidatedUpload:
    original_filename: str
    content_type: str
    extension: str
    byte_size: int
    sha256_hex: str


def sanitize_display_filename(raw_name: str | None, fallback_ext: str) -> str:
    """Strip directory traversal components and control chars for display only."""
    if not raw_name:
        return f"document.{fallback_ext}"
    cleaned = raw_name.replace("\x00", "").strip()
    cleaned = ntpath.basename(posixpath.basename(cleaned))
    cleaned = _UNSAFE_CHARS_RE.sub("_", cleaned).strip(" .")
    if not cleaned:
        return f"document.{fallback_ext}"
    return cleaned[:255]


def sniff_mime_type(data: bytes) -> str | None:
    """Detect supported document MIME type strictly from leading magic bytes."""
    if data.startswith(_PDF_MAGIC):
        return "application/pdf"
    if data.startswith(_PNG_MAGIC):
        return "image/png"
    if data.startswith(_JPEG_MAGIC):
        return "image/jpeg"
    return None


def compute_sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_upload_bytes(
    *,
    data: bytes,
    declared_content_type: str,
    raw_filename: str | None,
    max_bytes: int,
) -> ValidatedUpload:
    """Validate uploaded bytes against size limits, MIME allowlist, and magic bytes."""
    if len(data) == 0:
        raise ValidationAppError("Uploaded file is empty.")

    if len(data) > max_bytes:
        raise AppError(
            f"Uploaded file exceeds the maximum allowed size of {max_bytes} bytes.",
            code="payload_too_large",
            status_code=413,
        )

    normalized_mime = declared_content_type.split(";", 1)[0].strip().lower()
    if normalized_mime not in _MIME_TO_EXT:
        raise AppError(
            "Unsupported file type. Only PDF, PNG, and JPEG files are permitted.",
            code="unsupported_media_type",
            status_code=415,
        )

    detected_mime = sniff_mime_type(data)
    if detected_mime != normalized_mime:
        raise AppError(
            "File content signature does not match the declared media type.",
            code="mime_signature_mismatch",
            status_code=415,
        )

    extension = _MIME_TO_EXT[detected_mime]
    return ValidatedUpload(
        original_filename=sanitize_display_filename(raw_filename, extension),
        content_type=detected_mime,
        extension=extension,
        byte_size=len(data),
        sha256_hex=compute_sha256_hex(data),
    )
