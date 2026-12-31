"""Fail-closed OCR provider boundary (Phase 4 Task 4.1).

Never fabricates extracted text or calls external paid OCR APIs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

OCRStatusLiteral = Literal["deferred", "pending", "completed", "failed"]


@dataclass(frozen=True)
class OCRResult:
    status: OCRStatusLiteral
    provider: str
    extracted_text: str | None
    confidence: float | None
    message: str


class OCRProvider(Protocol):
    name: str

    def extract_text(self, *, content_type: str, data: bytes) -> OCRResult: ...


class DisabledOCRProvider:
    """Default safe OCR boundary until a real OCR engine is explicitly configured."""

    name = "disabled"

    def extract_text(self, *, content_type: str, data: bytes) -> OCRResult:
        return OCRResult(
            status="deferred",
            provider=self.name,
            extracted_text=None,
            confidence=None,
            message="OCR processing is not enabled on this server.",
        )
