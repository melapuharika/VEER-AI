"""Document ingestion, consent gating, quarantine storage, and metadata service."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.constants import AUDIT_DOCUMENT_DELETED, AUDIT_DOCUMENT_UPLOADED
from app.core.exceptions import AuthorizationError, NotFoundError
from app.database.base import utc_now
from app.models.document import MedicalDocument
from app.models.user import User
from app.repositories.consent_repo import ConsentRepository
from app.repositories.document_repo import DocumentRepository
from app.services.audit_service import AuditService
from app.services.document_storage import DocumentStorage
from app.services.document_validation import validate_upload_bytes
from app.services.ocr_provider import OCRProvider


class DocumentService:
    def __init__(
        self,
        *,
        db: Session,
        settings: Settings,
        storage: DocumentStorage,
        ocr_provider: OCRProvider,
    ) -> None:
        self._db = db
        self._settings = settings
        self._storage = storage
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
            ocr_result = self._ocr_provider.extract_text(
                content_type=validated.content_type,
                data=data,
            )
            doc = self._docs.create(
                document_id=document_id,
                user_id=current_user.id,
                original_filename=validated.original_filename,
                storage_key=storage_key,
                content_type=validated.content_type,
                byte_size=validated.byte_size,
                sha256_hex=validated.sha256_hex,
                quarantine_status="quarantined",
                ocr_status=ocr_result.status,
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
                    "ocr_status": ocr_result.status,
                },
            )
            self._db.commit()
            self._db.refresh(doc)
            return doc
        except Exception:
            self._db.rollback()
            self._storage.delete(key=storage_key)
            raise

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
