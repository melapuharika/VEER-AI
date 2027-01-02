"""Consent-gated, ownership-enforced quarantined medical document endpoints."""

from __future__ import annotations

import math
import uuid

from fastapi import APIRouter, Depends, Header, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError
from app.models.document import MedicalDocument
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.document import (
    DocumentCapabilitiesResponse,
    DocumentListResponse,
    DocumentOCRTextResponse,
    DocumentResponse,
)
from app.security.dependencies import (
    RequestContext,
    check_rate_limit,
    get_app_settings,
    get_current_user,
    get_db,
    get_document_storage,
    get_malware_scanner,
    get_ocr_provider,
    get_request_context,
    require_csrf_for_session,
)
from app.services.document_service import OCR_ATTRIBUTION_NOTICE, DocumentService
from app.services.document_storage import DocumentStorage
from app.services.malware_scanner import MalwareScanner
from app.services.ocr_provider import OCRProvider

router = APIRouter(prefix="/documents", tags=["documents"])


def _to_document_response(doc: MedicalDocument) -> DocumentResponse:
    base = DocumentResponse.model_validate(doc)
    return base.model_copy(
        update={
            "download_allowed": doc.quarantine_status == "clean" and doc.malware_status == "clean"
        }
    )


def _service(
    db: Session,
    settings: Settings,
    storage: DocumentStorage,
    scanner: MalwareScanner,
    ocr_provider: OCRProvider,
) -> DocumentService:
    return DocumentService(
        db=db,
        settings=settings,
        storage=storage,
        malware_scanner=scanner,
        ocr_provider=ocr_provider,
    )


@router.get(
    "/capabilities",
    response_model=DocumentCapabilitiesResponse,
    summary="Report non-sensitive document processing capabilities for the workspace UI",
)
def get_document_capabilities(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    storage: DocumentStorage = Depends(get_document_storage),
    scanner: MalwareScanner = Depends(get_malware_scanner),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
) -> DocumentCapabilitiesResponse:
    return _service(db, settings, storage, scanner, ocr_provider).get_capabilities()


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
    scanner: MalwareScanner = Depends(get_malware_scanner),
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
    doc = _service(db, settings, storage, scanner, ocr_provider).upload_document(
        current_user=current_user,
        data=bytes(buffer),
        declared_content_type=declared_content_type,
        raw_filename=x_document_filename,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return _to_document_response(doc)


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
    scanner: MalwareScanner = Depends(get_malware_scanner),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
) -> DocumentListResponse:
    docs, total = _service(db, settings, storage, scanner, ocr_provider).list_documents(
        current_user=current_user, page=page, page_size=page_size
    )
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    return DocumentListResponse(
        items=[_to_document_response(d) for d in docs],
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
    scanner: MalwareScanner = Depends(get_malware_scanner),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
) -> DocumentResponse:
    doc = _service(db, settings, storage, scanner, ocr_provider).get_document(
        current_user=current_user, document_id=document_id
    )
    return _to_document_response(doc)


@router.post(
    "/{document_id}/process",
    response_model=DocumentResponse,
    summary="Retry malware scanning and optional OCR within bounded attempt limits",
    dependencies=[
        Depends(require_csrf_for_session),
        Depends(
            check_rate_limit(
                bucket_name="document_process",
                limit_getter=lambda s: s.rate_limit_document_upload_per_minute,
            )
        ),
    ],
)
def reprocess_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    storage: DocumentStorage = Depends(get_document_storage),
    scanner: MalwareScanner = Depends(get_malware_scanner),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
    ctx: RequestContext = Depends(get_request_context),
) -> DocumentResponse:
    doc = _service(db, settings, storage, scanner, ocr_provider).reprocess_document(
        current_user=current_user,
        document_id=document_id,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return _to_document_response(doc)


@router.get(
    "/{document_id}/download",
    summary="Download a clean, malware-verified document owned by the authenticated user",
)
def download_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    storage: DocumentStorage = Depends(get_document_storage),
    scanner: MalwareScanner = Depends(get_malware_scanner),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
    ctx: RequestContext = Depends(get_request_context),
) -> Response:
    doc, data = _service(db, settings, storage, scanner, ocr_provider).download_document(
        current_user=current_user,
        document_id=document_id,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    safe_name = doc.original_filename.replace('"', "").replace("\r", "").replace("\n", "")
    return Response(
        content=data,
        media_type=doc.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{safe_name}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get(
    "/{document_id}/ocr",
    response_model=DocumentOCRTextResponse,
    summary="Retrieve sanitized OCR output for a clean document with attribution notice",
)
def get_document_ocr(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    storage: DocumentStorage = Depends(get_document_storage),
    scanner: MalwareScanner = Depends(get_malware_scanner),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
) -> DocumentOCRTextResponse:
    doc = _service(db, settings, storage, scanner, ocr_provider).get_ocr_output(
        current_user=current_user, document_id=document_id
    )
    return DocumentOCRTextResponse(
        document_id=doc.id,
        ocr_status=doc.ocr_status,
        ocr_provider=doc.ocr_provider,
        ocr_confidence=doc.ocr_confidence,
        ocr_page_count=doc.ocr_page_count,
        extracted_text=doc.ocr_extracted_text,
        attribution_notice=OCR_ATTRIBUTION_NOTICE,
    )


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
    scanner: MalwareScanner = Depends(get_malware_scanner),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
    ctx: RequestContext = Depends(get_request_context),
) -> MessageResponse:
    _service(db, settings, storage, scanner, ocr_provider).delete_document(
        current_user=current_user,
        document_id=document_id,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return MessageResponse(message="Document deleted and quarantined file purged.")
