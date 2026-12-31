"""Document storage abstraction supporting local quarantine and S3-compatible encrypted buckets.

Security invariants:
- Server-generated object keys only; path traversal, NUL, backslash, and leading slashes rejected.
- S3 adapter loads boto3 dynamically so single-node local mode requires zero AWS SDK overhead.
- Never logs bucket names, credentials, object keys, or internal endpoint errors.
"""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any, Protocol

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger(__name__)


def validate_storage_key(key: str) -> str:
    """Reject empty, absolute, backslash, NUL, or parent-traversal object keys."""
    if not key or "\x00" in key or "\\" in key or key.startswith("/"):
        raise ValueError("Invalid storage key.")
    parts = key.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise ValueError("Storage key contains invalid path segment.")
    return key


class DocumentStorage(Protocol):
    backend_name: str
    encrypted_at_rest: bool

    def put(self, *, key: str, data: bytes) -> None: ...

    def get(self, *, key: str, max_bytes: int) -> bytes: ...

    def exists(self, *, key: str) -> bool: ...

    def delete(self, *, key: str) -> None: ...

    def health_check(self) -> bool: ...


class S3ClientProtocol(Protocol):
    def put_object(self, **kwargs: Any) -> Any: ...

    def get_object(self, **kwargs: Any) -> Any: ...

    def head_object(self, **kwargs: Any) -> Any: ...

    def delete_object(self, **kwargs: Any) -> Any: ...

    def head_bucket(self, **kwargs: Any) -> Any: ...


class LocalQuarantinedStorage:
    """Writes quarantined document blobs outside static web roots with traversal checks."""

    backend_name = "local"
    encrypted_at_rest = False

    def __init__(self, root_dir: Path | str) -> None:
        self._root = Path(root_dir).resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    @property
    def root(self) -> Path:
        return self._root

    def _resolve_confined(self, key: str) -> Path:
        safe_key = validate_storage_key(key)
        candidate = (self._root / safe_key).resolve()
        if not candidate.is_relative_to(self._root) or candidate == self._root:
            raise ValueError("Storage key escapes quarantine root.")
        return candidate

    def put(self, *, key: str, data: bytes) -> None:
        target = self._resolve_confined(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def get(self, *, key: str, max_bytes: int) -> bytes:
        target = self._resolve_confined(key)
        if not target.is_file():
            raise FileNotFoundError("Document object missing.")
        size = target.stat().st_size
        if size > max_bytes:
            raise AppError(
                "Stored document exceeds configured read limit.",
                code="payload_too_large",
                status_code=413,
            )
        return target.read_bytes()

    def exists(self, *, key: str) -> bool:
        target = self._resolve_confined(key)
        return target.is_file()

    def delete(self, *, key: str) -> None:
        target = self._resolve_confined(key)
        target.unlink(missing_ok=True)

    def health_check(self) -> bool:
        return self._root.is_dir()


class S3CompatibleStorage:
    """Private S3-compatible object storage adapter (AWS S3 / MinIO) with SSE config."""

    backend_name = "s3"

    def __init__(
        self,
        *,
        client: S3ClientProtocol,
        bucket_name: str,
        sse_algorithm: str = "AES256",
        kms_key_id: str | None = None,
    ) -> None:
        if not bucket_name:
            raise ValueError("S3 bucket name is required.")
        if sse_algorithm not in {"AES256", "aws:kms"}:
            raise ValueError("Unsupported server-side encryption algorithm.")
        if sse_algorithm == "aws:kms" and not kms_key_id:
            raise ValueError("KMS key ID is required for aws:kms encryption.")
        self._client = client
        self._bucket = bucket_name
        self._sse_algorithm = sse_algorithm
        self._kms_key_id = kms_key_id
        self.encrypted_at_rest = True

    def put(self, *, key: str, data: bytes) -> None:
        safe_key = validate_storage_key(key)
        kwargs: dict[str, Any] = {
            "Bucket": self._bucket,
            "Key": safe_key,
            "Body": data,
            "ACL": "private",
            "ServerSideEncryption": self._sse_algorithm,
        }
        if self._sse_algorithm == "aws:kms" and self._kms_key_id:
            kwargs["SSEKMSKeyId"] = self._kms_key_id
        try:
            self._client.put_object(**kwargs)
        except Exception as exc:
            logger.error("s3_storage_put_failed", error_type=type(exc).__name__)
            raise AppError(
                "Document storage is temporarily unavailable.",
                code="storage_unavailable",
                status_code=503,
            ) from exc

    def get(self, *, key: str, max_bytes: int) -> bytes:
        safe_key = validate_storage_key(key)
        try:
            response = self._client.get_object(Bucket=self._bucket, Key=safe_key)
            body = response["Body"]
            chunks = bytearray()
            while True:
                chunk = body.read(min(65536, max_bytes + 1 - len(chunks)))
                if not chunk:
                    break
                chunks.extend(chunk)
                if len(chunks) > max_bytes:
                    raise AppError(
                        "Stored document exceeds configured read limit.",
                        code="payload_too_large",
                        status_code=413,
                    )
            return bytes(chunks)
        except AppError:
            raise
        except Exception as exc:
            logger.error("s3_storage_get_failed", error_type=type(exc).__name__)
            raise AppError(
                "Document could not be retrieved from storage.",
                code="storage_unavailable",
                status_code=503,
            ) from exc

    def exists(self, *, key: str) -> bool:
        safe_key = validate_storage_key(key)
        try:
            self._client.head_object(Bucket=self._bucket, Key=safe_key)
            return True
        except Exception:
            return False

    def delete(self, *, key: str) -> None:
        safe_key = validate_storage_key(key)
        try:
            self._client.delete_object(Bucket=self._bucket, Key=safe_key)
        except Exception as exc:
            logger.warning("s3_storage_delete_failed", error_type=type(exc).__name__)

    def health_check(self) -> bool:
        try:
            self._client.head_bucket(Bucket=self._bucket)
            return True
        except Exception:
            return False


def build_document_storage(settings: Settings) -> DocumentStorage:
    """Create configured storage backend without forcing boto3 in local mode."""
    if settings.document_storage_backend != "s3":
        return LocalQuarantinedStorage(settings.document_storage_root)

    if not settings.s3_bucket_name:
        raise ValueError("S3_BUCKET_NAME is required when DOCUMENT_STORAGE_BACKEND=s3.")

    try:
        boto3 = importlib.import_module("boto3")
        botocore_cfg = importlib.import_module("botocore.config")
        client_config = botocore_cfg.Config(
            connect_timeout=settings.s3_timeout_seconds,
            read_timeout=settings.s3_timeout_seconds,
            retries={"max_attempts": 2, "mode": "standard"},
            signature_version="s3v4",
        )
        client_kwargs: dict[str, Any] = {
            "service_name": "s3",
            "region_name": settings.s3_region,
            "config": client_config,
        }
        if settings.s3_endpoint_url:
            client_kwargs["endpoint_url"] = settings.s3_endpoint_url
        if settings.s3_access_key_id and settings.s3_secret_access_key:
            client_kwargs["aws_access_key_id"] = settings.s3_access_key_id
            client_kwargs["aws_secret_access_key"] = settings.s3_secret_access_key
        client = boto3.client(**client_kwargs)
    except Exception as exc:
        logger.error("s3_storage_init_failed", error_type=type(exc).__name__)
        raise RuntimeError(
            "Failed to initialize S3-compatible storage backend; ensure boto3 is installed."
        ) from exc

    return S3CompatibleStorage(
        client=client,
        bucket_name=settings.s3_bucket_name,
        sse_algorithm=settings.s3_sse_algorithm,
        kms_key_id=settings.s3_kms_key_id,
    )
