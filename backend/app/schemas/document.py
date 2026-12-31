"""Pydantic schemas for quarantined medical document metadata APIs."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

DocumentMimeType = Literal["application/pdf", "image/png", "image/jpeg"]
QuarantineStatus = Literal["quarantined", "clean", "rejected"]
OCRStatus = Literal["deferred", "pending", "completed", "failed"]


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    original_filename: str
    content_type: DocumentMimeType
    byte_size: int
    sha256_hex: str
    quarantine_status: QuarantineStatus
    ocr_status: OCRStatus
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
