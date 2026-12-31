"""Consent-gated, ownership-enforced quarantined medical document endpoints."""

from __future__ import annotations

import math
import uuid

from fastapi import APIRouter, Depends, Header, Query, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.document import DocumentListResponse, DocumentResponse
from app.security.dependencies import (
    RequestContext,
    check_rate_limit,
    get_app_settings,
    get_current_user,
    get_db,
    get_document_storage,
    get_ocr_provider,
    get_request_context,
    require_csrf_for_session,
)
from app.services.document_service import DocumentService
from app.services.document_storage import DocumentStorage
from app.services.ocr_provider import OCRProvider

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a medical document (PDF, PNG, JPEG) into quarantined storage",
    dependencies=[
        Depends(require_csrf_for_session),
        Depends(
            check_rate_limit(
                bucket_name="document_upload",
                limit_getter=lambda s: s.rate_limit_document_upload_per_minute,
            )
        ),
    ],
)
async def upload_document(
    request: Request,
    x_document_filename: str | None = Header(default=None, alias="X-Document-Filename"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    storage: DocumentStorage = Depends(get_document_storage),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
    ctx: RequestContext = Depends(get_request_context),
) -> DocumentResponse:
    max_bytes = settings.document_max_upload_bytes
    buffer = bytearray()
    async for chunk in request.stream():
        buffer.extend(chunk)
        if len(buffer) > max_bytes:
            raise AppError(
                f"Uploaded file exceeds the maximum allowed size of {max_bytes} bytes.",
                code="payload_too_large",
                status_code=413,
            )

    declared_content_type = request.headers.get("content-type", "")
    doc = DocumentService(
        db=db,
        settings=settings,
        storage=storage,
        ocr_provider=ocr_provider,
    ).upload_document(
        current_user=current_user,
        data=bytes(buffer),
        declared_content_type=declared_content_type,
        raw_filename=x_document_filename,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return DocumentResponse.model_validate(doc)


@router.get(
    "",
    response_model=DocumentListResponse,
    summary="List paginated document metadata owned by the authenticated user",
)
def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    storage: DocumentStorage = Depends(get_document_storage),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
) -> DocumentListResponse:
    docs, total = DocumentService(
        db=db,
        settings=settings,
        storage=storage,
        ocr_provider=ocr_provider,
    ).list_documents(current_user=current_user, page=page, page_size=page_size)
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    return DocumentListResponse(
        items=[DocumentResponse.model_validate(d) for d in docs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get metadata for a single document owned by the authenticated user",
)
def get_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    storage: DocumentStorage = Depends(get_document_storage),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
) -> DocumentResponse:
    doc = DocumentService(
        db=db,
        settings=settings,
        storage=storage,
        ocr_provider=ocr_provider,
    ).get_document(current_user=current_user, document_id=document_id)
    return DocumentResponse.model_validate(doc)


@router.delete(
    "/{document_id}",
    response_model=MessageResponse,
    summary="Delete a document and purge its quarantined file blob",
    dependencies=[Depends(require_csrf_for_session)],
)
def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    storage: DocumentStorage = Depends(get_document_storage),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
    ctx: RequestContext = Depends(get_request_context),
) -> MessageResponse:
    DocumentService(
        db=db,
        settings=settings,
        storage=storage,
        ocr_provider=ocr_provider,
    ).delete_document(
        current_user=current_user,
        document_id=document_id,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return MessageResponse(message="Document deleted and quarantined file purged.")
