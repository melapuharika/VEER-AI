"""MedicalDocument repository enforcing owner isolation and active-record filtering."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.document import MedicalDocument


class DocumentRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def create(
        self,
        *,
        document_id: uuid.UUID,
        user_id: uuid.UUID,
        original_filename: str,
        storage_key: str,
        storage_backend: str,
        storage_encrypted: bool,
        content_type: str,
        byte_size: int,
        sha256_hex: str,
        quarantine_status: str,
        malware_status: str,
        ocr_status: str,
        max_processing_attempts: int = 3,
    ) -> MedicalDocument:
        doc = MedicalDocument(
            id=document_id,
            user_id=user_id,
            original_filename=original_filename,
            storage_key=storage_key,
            storage_backend=storage_backend,
            storage_encrypted=storage_encrypted,
            content_type=content_type,
            byte_size=byte_size,
            sha256_hex=sha256_hex,
            quarantine_status=quarantine_status,
            malware_status=malware_status,
            ocr_status=ocr_status,
            max_processing_attempts=max_processing_attempts,
        )
        self._db.add(doc)
        self._db.flush()
        return doc

    def get_active_by_id_for_user(
        self, document_id: uuid.UUID, user_id: uuid.UUID
    ) -> MedicalDocument | None:
        stmt = select(MedicalDocument).where(
            MedicalDocument.id == document_id,
            MedicalDocument.user_id == user_id,
            MedicalDocument.deleted_at.is_(None),
        )
        return self._db.execute(stmt).scalar_one_or_none()

    def list_active_for_user(
        self,
        user_id: uuid.UUID,
        *,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[MedicalDocument], int]:
        filters = [
            MedicalDocument.user_id == user_id,
            MedicalDocument.deleted_at.is_(None),
        ]
        count_stmt = select(func.count()).select_from(MedicalDocument).where(*filters)
        total = int(self._db.execute(count_stmt).scalar_one())

        stmt = (
            select(MedicalDocument)
            .where(*filters)
            .order_by(MedicalDocument.created_at.desc(), MedicalDocument.id.desc())
            .offset(offset)
            .limit(limit)
        )
        items = list(self._db.execute(stmt).scalars().all())
        return items, total

    def list_clean_with_ocr_for_user(
        self,
        user_id: uuid.UUID,
        *,
        limit: int = 5,
    ) -> list[MedicalDocument]:
        stmt = (
            select(MedicalDocument)
            .where(
                MedicalDocument.user_id == user_id,
                MedicalDocument.deleted_at.is_(None),
                MedicalDocument.quarantine_status == "clean",
                MedicalDocument.malware_status == "clean",
                MedicalDocument.ocr_status == "completed",
                MedicalDocument.ocr_extracted_text.is_not(None),
            )
            .order_by(MedicalDocument.created_at.desc(), MedicalDocument.id.desc())
            .limit(limit)
        )
        return list(self._db.execute(stmt).scalars().all())

    def mark_deleted(self, doc: MedicalDocument, *, when: datetime) -> None:
        doc.deleted_at = when
        self._db.add(doc)
        self._db.flush()
