"""Pydantic schemas for quarantined medical document metadata, processing, and capabilities."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

DocumentMimeType = Literal["application/pdf", "image/png", "image/jpeg"]
QuarantineStatus = Literal["quarantined", "clean", "rejected"]
MalwareStatus = Literal[
    "unscanned",
    "scanning",
    "clean",
    "infected",
    "scan_unavailable",
    "scan_error",
]
OCRStatus = Literal["deferred", "pending", "processing", "completed", "failed", "rejected"]
StorageBackend = Literal["local", "s3"]


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    original_filename: str
    content_type: DocumentMimeType
    byte_size: int
    sha256_hex: str
    storage_backend: StorageBackend
    storage_encrypted: bool
    quarantine_status: QuarantineStatus
    malware_status: MalwareStatus
    malware_scanner: str | None
    malware_scanned_at: datetime | None
    ocr_status: OCRStatus
    ocr_provider: str | None
    ocr_confidence: float | None
    ocr_page_count: int | None
    ocr_error_code: str | None
    ocr_processed_at: datetime | None
    processing_attempts: int
    max_processing_attempts: int
    download_allowed: bool = False
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DocumentOCRTextResponse(BaseModel):
    document_id: uuid.UUID
    ocr_status: OCRStatus
    ocr_provider: str | None
    ocr_confidence: float | None
    ocr_page_count: int | None
    extracted_text: str | None
    attribution_notice: str


class DocumentCapabilitiesResponse(BaseModel):
    storage_backend: StorageBackend
    storage_encrypted: bool
    malware_scanner_provider: Literal["disabled", "clamd", "clamscan"]
    malware_scan_required: bool
    ocr_provider: Literal["disabled", "tesseract"]
    ocr_languages: list[str]
    max_upload_bytes: int
    allowed_mime_types: list[DocumentMimeType]
