"""Document ingestion, consent gating, quarantine storage, scan/OCR orchestration service."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.constants import (
    AUDIT_DOCUMENT_DELETED,
    AUDIT_DOCUMENT_DOWNLOADED,
    AUDIT_DOCUMENT_PROCESS_REQUESTED,
    AUDIT_DOCUMENT_UPLOADED,
)
from app.core.exceptions import AuthorizationError, ConflictError, NotFoundError
from app.database.base import utc_now
from app.models.document import MedicalDocument
from app.models.user import User
from app.repositories.consent_repo import ConsentRepository
from app.repositories.document_repo import DocumentRepository
from app.schemas.document import DocumentCapabilitiesResponse, DocumentMimeType
from app.services.audit_service import AuditService
from app.services.document_storage import DocumentStorage
from app.services.document_validation import validate_upload_bytes
from app.services.document_worker import DocumentProcessingWorker
from app.services.malware_scanner import MalwareScanner
from app.services.ocr_provider import OCRProvider

OCR_ATTRIBUTION_NOTICE = (
    "Unverified OCR output. Compare against the original source document. "
    "Not a clinical interpretation or medical diagnosis."
)


class DocumentService:
    def __init__(
        self,
        *,
        db: Session,
        settings: Settings,
        storage: DocumentStorage,
        malware_scanner: MalwareScanner,
        ocr_provider: OCRProvider,
    ) -> None:
        self._db = db
        self._settings = settings
        self._storage = storage
        self._scanner = malware_scanner
        self._ocr_provider = ocr_provider
        self._consents = ConsentRepository(db)
        self._docs = DocumentRepository(db)
        self._audit = AuditService(db)

    def _require_health_data_consent(self, user_id: uuid.UUID) -> None:
        latest, _ = self._consents.list_history_for_user(
            user_id,
            consent_type="health_data_notice",
            offset=0,
            limit=1,
        )
        if not latest or not latest[0].granted:
            raise AuthorizationError(
                "Active health_data_notice consent is required before uploading documents.",
                code="consent_required",
            )

    def get_capabilities(self) -> DocumentCapabilitiesResponse:
        backend = "s3" if self._storage.backend_name == "s3" else "local"
        scanner_name = self._scanner.name
        scanner_provider = (
            "clamd"
            if scanner_name == "clamd"
            else "clamscan"
            if scanner_name == "clamscan"
            else "disabled"
        )
        ocr_provider = "tesseract" if self._ocr_provider.name == "tesseract" else "disabled"
        allowed_mimes: list[DocumentMimeType] = ["application/pdf", "image/png", "image/jpeg"]
        return DocumentCapabilitiesResponse(
            storage_backend=backend,
            storage_encrypted=self._storage.encrypted_at_rest,
            malware_scanner_provider=scanner_provider,
            malware_scan_required=self._settings.malware_scan_required,
            ocr_provider=ocr_provider,
            ocr_languages=self._settings.ocr_languages.split("+"),
            max_upload_bytes=self._settings.document_max_upload_bytes,
            allowed_mime_types=allowed_mimes,
        )

    def upload_document(
        self,
        *,
        current_user: User,
        data: bytes,
        declared_content_type: str,
        raw_filename: str | None,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> MedicalDocument:
        self._require_health_data_consent(current_user.id)

        validated = validate_upload_bytes(
            data=data,
            declared_content_type=declared_content_type,
            raw_filename=raw_filename,
            max_bytes=self._settings.document_max_upload_bytes,
        )

        document_id = uuid.uuid4()
        storage_key = f"{current_user.id}/{document_id}.{validated.extension}"

        self._storage.put(key=storage_key, data=data)
        try:
            doc = self._docs.create(
                document_id=document_id,
                user_id=current_user.id,
                original_filename=validated.original_filename,
                storage_key=storage_key,
                storage_backend=self._storage.backend_name,
                storage_encrypted=self._storage.encrypted_at_rest,
                content_type=validated.content_type,
                byte_size=validated.byte_size,
                sha256_hex=validated.sha256_hex,
                quarantine_status="quarantined",
                malware_status="unscanned",
                ocr_status="deferred",
                max_processing_attempts=self._settings.document_max_processing_attempts,
            )
            self._audit.record(
                event_type=AUDIT_DOCUMENT_UPLOADED,
                outcome="success",
                user_id=current_user.id,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={
                    "document_id": str(document_id),
                    "content_type": validated.content_type,
                    "byte_size": validated.byte_size,
                    "storage_backend": self._storage.backend_name,
                    "ocr_status": "deferred",
                },
            )
            self._db.commit()
            self._db.refresh(doc)
        except Exception:
            self._db.rollback()
            self._storage.delete(key=storage_key)
            raise

        # Execute fail-closed scan (+ optional OCR only if scan returns 'clean').
        worker = DocumentProcessingWorker(
            db=self._db,
            settings=self._settings,
            storage=self._storage,
            malware_scanner=self._scanner,
            ocr_provider=self._ocr_provider,
        )
        processed = worker.process_document(doc.id, request_id=request_id)
        return processed or doc

    def reprocess_document(
        self,
        *,
        current_user: User,
        document_id: uuid.UUID,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> MedicalDocument:
        doc = self._docs.get_active_by_id_for_user(document_id, current_user.id)
        if doc is None:
            raise NotFoundError("Document was not found.")
        if doc.quarantine_status == "rejected":
            raise ConflictError(
                "Rejected documents cannot be reprocessed.",
                code="document_rejected",
            )
        if doc.processing_attempts >= doc.max_processing_attempts:
            raise ConflictError(
                "Maximum processing attempts reached for this document.",
                code="retry_limit_reached",
            )

        self._audit.record_and_commit(
            event_type=AUDIT_DOCUMENT_PROCESS_REQUESTED,
            outcome="success",
            user_id=current_user.id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={"document_id": str(doc.id)},
        )

        worker = DocumentProcessingWorker(
            db=self._db,
            settings=self._settings,
            storage=self._storage,
            malware_scanner=self._scanner,
            ocr_provider=self._ocr_provider,
        )
        processed = worker.process_document(doc.id, request_id=request_id)
        if processed is None:
            raise ConflictError(
                "Document is currently being processed or unavailable for retry.",
                code="processing_locked",
            )
        return processed

    def list_documents(
        self,
        *,
        current_user: User,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[MedicalDocument], int]:
        offset = (page - 1) * page_size
        return self._docs.list_active_for_user(
            current_user.id,
            offset=offset,
            limit=page_size,
        )

    def get_document(
        self,
        *,
        current_user: User,
        document_id: uuid.UUID,
    ) -> MedicalDocument:
        doc = self._docs.get_active_by_id_for_user(document_id, current_user.id)
        if doc is None:
            raise NotFoundError("Document was not found.")
        return doc

    def download_document(
        self,
        *,
        current_user: User,
        document_id: uuid.UUID,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> tuple[MedicalDocument, bytes]:
        doc = self._docs.get_active_by_id_for_user(document_id, current_user.id)
        if doc is None:
            raise NotFoundError("Document was not found.")
        if doc.quarantine_status != "clean" or doc.malware_status != "clean":
            code = (
                "document_rejected"
                if doc.quarantine_status == "rejected"
                else "document_quarantined"
            )
            raise AuthorizationError(
                "Document cannot be downloaded until malware scanning marks it clean.",
                code=code,
            )

        data = self._storage.get(
            key=doc.storage_key, max_bytes=self._settings.document_max_upload_bytes
        )
        self._audit.record_and_commit(
            event_type=AUDIT_DOCUMENT_DOWNLOADED,
            outcome="success",
            user_id=current_user.id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={"document_id": str(doc.id)},
        )
        return doc, data

    def get_ocr_output(
        self,
        *,
        current_user: User,
        document_id: uuid.UUID,
    ) -> MedicalDocument:
        doc = self._docs.get_active_by_id_for_user(document_id, current_user.id)
        if doc is None:
            raise NotFoundError("Document was not found.")
        if doc.quarantine_status != "clean" or doc.malware_status != "clean":
            raise AuthorizationError(
                "OCR output is withheld until malware scanning marks the document clean.",
                code="document_quarantined",
            )
        return doc

    def delete_document(
        self,
        *,
        current_user: User,
        document_id: uuid.UUID,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> None:
        doc = self._docs.get_active_by_id_for_user(document_id, current_user.id)
        if doc is None:
            raise NotFoundError("Document was not found.")

        storage_key = doc.storage_key
        now = utc_now()
        self._docs.mark_deleted(doc, when=now)
        self._audit.record(
            event_type=AUDIT_DOCUMENT_DELETED,
            outcome="success",
            user_id=current_user.id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={"document_id": str(document_id)},
        )
        self._db.commit()
        self._storage.delete(key=storage_key)
