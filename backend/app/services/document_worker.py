"""Idempotent, bounded document scanning and OCR processing worker (Task 4.3).

IMPORTANT: The in-process queue dispatcher is intended for single-instance local
development only and is NOT durable across restarts. Durable state lives inside
the medical_documents table with atomic claim leases and bounded retry counters.
"""

from __future__ import annotations

import queue
import uuid
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.constants import (
    AUDIT_DOCUMENT_OCR_COMPLETED,
    AUDIT_DOCUMENT_OCR_FAILED,
    AUDIT_DOCUMENT_SCANNED,
)
from app.core.logging import get_logger
from app.database.base import utc_now
from app.models.document import MedicalDocument
from app.services.audit_service import AuditService
from app.services.document_storage import DocumentStorage
from app.services.malware_scanner import MalwareScanner
from app.services.ocr_provider import OCRProvider

logger = get_logger(__name__)


class DocumentProcessingWorker:
    """Executes fail-closed malware scan -> quarantine release -> optional OCR pipeline."""

    def __init__(
        self,
        *,
        db: Session,
        settings: Settings,
        storage: DocumentStorage,
        malware_scanner: MalwareScanner,
        ocr_provider: OCRProvider,
        worker_id: str | None = None,
    ) -> None:
        self._db = db
        self._settings = settings
        self._storage = storage
        self._scanner = malware_scanner
        self._ocr = ocr_provider
        self._worker_id = worker_id or f"worker-{uuid.uuid4().hex[:8]}"
        self._audit = AuditService(db)

    def _claim_document(self, document_id: uuid.UUID) -> MedicalDocument | None:
        now = utc_now()
        stale_before = now - timedelta(seconds=self._settings.document_processing_lock_ttl_seconds)
        claim_stmt = (
            update(MedicalDocument)
            .where(
                MedicalDocument.id == document_id,
                MedicalDocument.deleted_at.is_(None),
                MedicalDocument.quarantine_status != "rejected",
                MedicalDocument.processing_attempts < MedicalDocument.max_processing_attempts,
                (
                    MedicalDocument.processing_locked_at.is_(None)
                    | (MedicalDocument.processing_locked_at < stale_before)
                ),
            )
            .values(
                processing_locked_at=now,
                processing_lock_owner=self._worker_id,
                processing_attempts=MedicalDocument.processing_attempts + 1,
                updated_at=now,
            )
        )
        res = self._db.execute(claim_stmt)
        if int(res.rowcount or 0) != 1:  # type: ignore[attr-defined]
            self._db.rollback()
            return None
        self._db.commit()
        return self._db.execute(
            select(MedicalDocument).where(MedicalDocument.id == document_id)
        ).scalar_one_or_none()

    def _find_cached_ocr_for_owner(
        self, *, user_id: uuid.UUID, sha256_hex: str, exclude_id: uuid.UUID
    ) -> MedicalDocument | None:
        stmt = (
            select(MedicalDocument)
            .where(
                MedicalDocument.user_id == user_id,
                MedicalDocument.id != exclude_id,
                MedicalDocument.deleted_at.is_(None),
                MedicalDocument.quarantine_status == "clean",
                MedicalDocument.ocr_status == "completed",
                MedicalDocument.ocr_content_sha256 == sha256_hex,
                MedicalDocument.ocr_extracted_text.is_not(None),
            )
            .order_by(MedicalDocument.ocr_processed_at.desc())
            .limit(1)
        )
        return self._db.execute(stmt).scalar_one_or_none()

    def process_document(
        self,
        document_id: uuid.UUID,
        *,
        request_id: str | None = None,
    ) -> MedicalDocument | None:
        """Claim and execute scan + optional OCR idempotently; returns updated doc or None."""
        doc = self._claim_document(document_id)
        if doc is None:
            return None

        try:
            data = self._storage.get(
                key=doc.storage_key, max_bytes=self._settings.document_max_upload_bytes
            )
        except Exception as exc:
            logger.warning("worker_storage_read_failed", error_type=type(exc).__name__)
            now = utc_now()
            doc.ocr_status = "failed"
            doc.ocr_error_code = "storage_read_failed"
            doc.processing_locked_at = None
            doc.processing_lock_owner = None
            doc.updated_at = now
            self._db.add(doc)
            self._db.commit()
            return doc

        # Step 1: Fail-closed malware scan gate
        now = utc_now()
        if doc.malware_status != "clean":
            scan_res = self._scanner.scan_bytes(data)
            doc.malware_status = scan_res.status
            doc.malware_scanner = scan_res.provider
            doc.malware_scanned_at = now

            if scan_res.status == "infected":
                doc.quarantine_status = "rejected"
                doc.ocr_status = "rejected"
                doc.ocr_error_code = "malware_detected"
            elif scan_res.status == "clean":
                doc.quarantine_status = "clean"
            else:
                # scan_unavailable / scan_error MUST remain quarantined (fail closed).
                doc.quarantine_status = "quarantined"
                doc.ocr_status = "deferred"

            self._audit.record(
                event_type=AUDIT_DOCUMENT_SCANNED,
                outcome=(
                    "success"
                    if scan_res.status == "clean"
                    else "denied"
                    if scan_res.status == "infected"
                    else "failure"
                ),
                user_id=doc.user_id,
                request_id=request_id,
                ip_address_hash=None,
                user_agent=None,
                metadata={
                    "document_id": str(doc.id),
                    "malware_status": doc.malware_status,
                    "quarantine_status": doc.quarantine_status,
                    "scanner_provider": scan_res.provider,
                    "attempt": doc.processing_attempts,
                },
            )

            # Never proceed to OCR unless malware scan passed cleanly.
            if doc.quarantine_status != "clean":
                doc.processing_locked_at = None
                doc.processing_lock_owner = None
                doc.updated_at = now
                self._db.add(doc)
                self._db.commit()
                self._db.refresh(doc)
                return doc

        # Step 2: Optional OCR (only runs for clean, non-rejected documents)
        if doc.ocr_status == "completed":
            doc.processing_locked_at = None
            doc.processing_lock_owner = None
            doc.updated_at = now
            self._db.add(doc)
            self._db.commit()
            return doc

        cached = self._find_cached_ocr_for_owner(
            user_id=doc.user_id,
            sha256_hex=doc.sha256_hex,
            exclude_id=doc.id,
        )
        if cached is not None:
            doc.ocr_status = "completed"
            doc.ocr_provider = cached.ocr_provider
            doc.ocr_extracted_text = cached.ocr_extracted_text
            doc.ocr_confidence = cached.ocr_confidence
            doc.ocr_page_count = cached.ocr_page_count
            doc.ocr_content_sha256 = doc.sha256_hex
            doc.ocr_error_code = None
            doc.ocr_processed_at = now
            self._audit.record(
                event_type=AUDIT_DOCUMENT_OCR_COMPLETED,
                outcome="success",
                user_id=doc.user_id,
                request_id=request_id,
                ip_address_hash=None,
                user_agent=None,
                metadata={
                    "document_id": str(doc.id),
                    "ocr_status": "completed",
                    "ocr_provider": cached.ocr_provider or "cache",
                },
            )
        else:
            ocr_res = self._ocr.extract_text(content_type=doc.content_type, data=data)
            doc.ocr_status = ocr_res.status
            doc.ocr_provider = ocr_res.provider
            doc.ocr_page_count = ocr_res.page_count
            doc.ocr_error_code = ocr_res.error_code
            if ocr_res.status == "completed":
                doc.ocr_extracted_text = ocr_res.extracted_text
                doc.ocr_confidence = ocr_res.confidence
                doc.ocr_content_sha256 = doc.sha256_hex
                doc.ocr_processed_at = now
                self._audit.record(
                    event_type=AUDIT_DOCUMENT_OCR_COMPLETED,
                    outcome="success",
                    user_id=doc.user_id,
                    request_id=request_id,
                    ip_address_hash=None,
                    user_agent=None,
                    metadata={
                        "document_id": str(doc.id),
                        "ocr_status": "completed",
                        "ocr_provider": ocr_res.provider,
                    },
                )
            elif ocr_res.status in {"failed", "rejected"}:
                self._audit.record(
                    event_type=AUDIT_DOCUMENT_OCR_FAILED,
                    outcome="failure",
                    user_id=doc.user_id,
                    request_id=request_id,
                    ip_address_hash=None,
                    user_agent=None,
                    metadata={
                        "document_id": str(doc.id),
                        "ocr_status": ocr_res.status,
                        "ocr_provider": ocr_res.provider,
                        "ocr_error_code": ocr_res.error_code or "unknown",
                    },
                )

        doc.processing_locked_at = None
        doc.processing_lock_owner = None
        doc.updated_at = now
        self._db.add(doc)
        self._db.commit()
        self._db.refresh(doc)
        return doc


class BoundedInMemoryJobQueue:
    """Bounded local-dev queue wrapper; never claims cross-restart durability."""

    def __init__(self, max_size: int = 64) -> None:
        self._queue: queue.Queue[uuid.UUID] = queue.Queue(maxsize=max_size)

    def enqueue(self, document_id: uuid.UUID) -> bool:
        try:
            self._queue.put_nowait(document_id)
            return True
        except queue.Full:
            return False

    def dequeue_nowait(self) -> uuid.UUID | None:
        try:
            return self._queue.get_nowait()
        except queue.Empty:
            return None

    @property
    def size(self) -> int:
        return self._queue.qsize()
