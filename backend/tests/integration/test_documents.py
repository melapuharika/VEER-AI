"""Integration and security tests for Phase 4 Task 4.1 document endpoints & migration 0005."""

from __future__ import annotations

import hashlib
import uuid
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from app.core.config import Settings, clear_settings_cache
from app.main import create_app
from app.services.document_storage import LocalQuarantinedStorage
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect

PDF_SAMPLE = b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"
PNG_SAMPLE = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
JPEG_SAMPLE = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"


def _build_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, max_upload_bytes: int = 1024 * 1024
) -> tuple[TestClient, Path]:
    db_path = tmp_path / "docs_test.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    quarantine_dir = tmp_path / "quarantine"
    monkeypatch.setenv("DATABASE_URL", db_url)
    clear_settings_cache()
    settings = Settings(
        environment="test",
        database_url=db_url,
        session_secret_key="doc-test-session-secret-0123456789abcdef012345",
        csrf_secret_key="doc-test-csrf-secret-fedcba9876543210fedcba98",
        allowed_origins="http://127.0.0.1:5173",
        trusted_hosts="testserver,127.0.0.1,localhost",
        argon2_time_cost=2,
        argon2_memory_cost=16384,
        argon2_parallelism=1,
        document_storage_root=str(quarantine_dir),
        document_max_upload_bytes=max_upload_bytes,
    )
    backend_root = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_root / "migrations"))
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    command.upgrade(cfg, "head")

    app = create_app(
        settings=settings,
        document_storage=LocalQuarantinedStorage(quarantine_dir),
    )
    return TestClient(app), quarantine_dir


def _register_and_get_csrf(client: TestClient, email: str, password: str) -> str:
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    resp = client.post(
        "/api/v1/auth/register",
        headers={"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": csrf},
        json={
            "email": email,
            "password": password,
            "display_name": "Doc Tester",
            "accept_terms": True,
            "accept_privacy": True,
            "acknowledge_ai_disclaimer": True,
        },
    )
    assert resp.status_code == 201, resp.text
    return str(resp.json()["csrf_token"])


def _grant_health_data_consent(client: TestClient, csrf: str) -> None:
    resp = client.post(
        "/api/v1/users/me/consents",
        headers={"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": csrf},
        json={
            "consent_type": "health_data_notice",
            "policy_version": "1.0.0",
            "granted": True,
        },
    )
    assert resp.status_code == 201, resp.text


@pytest.mark.integration
@pytest.mark.security
def test_document_upload_lifecycle_security_and_isolation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, quarantine_dir = _build_client(tmp_path, monkeypatch, max_upload_bytes=2048)

    # 1. Unauthenticated denied (401)
    assert client.get("/api/v1/documents").status_code == 401
    assert (
        client.post(
            "/api/v1/documents",
            headers={"Origin": "http://127.0.0.1:5173", "Content-Type": "application/pdf"},
            content=PDF_SAMPLE,
        ).status_code
        == 401
    )

    # 2. Register User A (no health_data_notice consent yet)
    csrf_a = _register_and_get_csrf(client, "alice.docs@example.com", "P8#vK3mQ9xT2rW!")
    auth_a = {"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": csrf_a}

    # Missing CSRF rejected (403)
    assert (
        client.post(
            "/api/v1/documents",
            headers={"Origin": "http://127.0.0.1:5173", "Content-Type": "application/pdf"},
            content=PDF_SAMPLE,
        ).status_code
        == 403
    )

    # Missing health_data_notice consent rejected (403 consent_required)
    no_consent = client.post(
        "/api/v1/documents",
        headers={**auth_a, "Content-Type": "application/pdf"},
        content=PDF_SAMPLE,
    )
    assert no_consent.status_code == 403
    assert no_consent.json()["error"]["code"] == "consent_required"

    # Grant explicit opt-in consent
    _grant_health_data_consent(client, csrf_a)

    # Spoofed extension / bad magic bytes rejected (415)
    spoof = client.post(
        "/api/v1/documents",
        headers={
            **auth_a,
            "Content-Type": "application/pdf",
            "X-Document-Filename": "fake.pdf",
        },
        content=b"MZ-not-a-pdf",
    )
    assert spoof.status_code == 415

    # Empty upload rejected (422)
    empty = client.post(
        "/api/v1/documents",
        headers={**auth_a, "Content-Type": "application/pdf"},
        content=b"",
    )
    assert empty.status_code == 422

    # Oversize upload rejected (413)
    oversize = client.post(
        "/api/v1/documents",
        headers={**auth_a, "Content-Type": "application/pdf"},
        content=PDF_SAMPLE + b"A" * 3000,
    )
    assert oversize.status_code == 413

    # Valid PDF, PNG, JPEG uploads succeed and sanitize traversal filename
    r_pdf = client.post(
        "/api/v1/documents",
        headers={
            **auth_a,
            "Content-Type": "application/pdf",
            "X-Document-Filename": "../../secret/blood_panel.pdf",
        },
        content=PDF_SAMPLE,
    )
    assert r_pdf.status_code == 201, r_pdf.text
    doc_pdf = r_pdf.json()
    assert doc_pdf["original_filename"] == "blood_panel.pdf"
    assert doc_pdf["quarantine_status"] == "quarantined"
    assert doc_pdf["ocr_status"] == "deferred"
    assert doc_pdf["sha256_hex"] == hashlib.sha256(PDF_SAMPLE).hexdigest()
    assert "storage_key" not in doc_pdf

    r_png = client.post(
        "/api/v1/documents",
        headers={**auth_a, "Content-Type": "image/png", "X-Document-Filename": "xray.png"},
        content=PNG_SAMPLE,
    )
    assert r_png.status_code == 201
    r_jpg = client.post(
        "/api/v1/documents",
        headers={**auth_a, "Content-Type": "image/jpeg", "X-Document-Filename": "rx.jpg"},
        content=JPEG_SAMPLE,
    )
    assert r_jpg.status_code == 201

    stored_files = [p for p in quarantine_dir.rglob("*") if p.is_file()]
    assert len(stored_files) == 3

    # List returns all 3 owned docs
    r_list = client.get("/api/v1/documents?page=1&page_size=10")
    assert r_list.status_code == 200
    assert r_list.json()["total"] == 3

    # Audit metadata hygiene: filename never appears in activity metadata
    activity = client.get("/api/v1/users/me/activity?event_type=document.uploaded&page_size=10")
    assert activity.status_code == 200
    assert activity.json()["total"] == 3
    for ev in activity.json()["items"]:
        assert "blood_panel" not in str(ev["metadata"])
        assert "document_id" in ev["metadata"]
        assert ev["metadata"]["ocr_status"] == "deferred"

    # Cross-user isolation (User B gets 404 on User A's document)
    doc_id = doc_pdf["id"]
    client_b, _ = _build_client(tmp_path, monkeypatch, max_upload_bytes=2048)
    csrf_b = _register_and_get_csrf(client_b, "bob.docs@example.com", "Q7#mN4kL8xP3vZ!")
    assert client_b.get(f"/api/v1/documents/{doc_id}").status_code == 404
    assert (
        client_b.delete(
            f"/api/v1/documents/{doc_id}",
            headers={"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": csrf_b},
        ).status_code
        == 404
    )
    assert client_b.get("/api/v1/documents").json()["total"] == 0

    # Owner deletes PDF -> blob purged from disk, GET returns 404
    r_del = client.delete(f"/api/v1/documents/{doc_id}", headers=auth_a)
    assert r_del.status_code == 200
    assert client.get(f"/api/v1/documents/{doc_id}").status_code == 404
    assert client.get(f"/api/v1/documents/{uuid.uuid4()}").status_code == 404
    remaining_files = [p for p in quarantine_dir.rglob("*") if p.is_file()]
    assert len(remaining_files) == 2


@pytest.mark.integration
def test_migration_0005_upgrade_downgrade_upgrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = tmp_path / "mig_0005.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    clear_settings_cache()
    backend_root = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_root / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(cfg, "0004_account_lifecycle_and_exports")
    engine = create_engine(db_url)
    assert "medical_documents" not in inspect(engine).get_table_names()

    command.upgrade(cfg, "0005_medical_documents")
    assert "medical_documents" in inspect(engine).get_table_names()

    command.downgrade(cfg, "0004_account_lifecycle_and_exports")
    assert "medical_documents" not in inspect(engine).get_table_names()

    command.upgrade(cfg, "head")
    assert "medical_documents" in inspect(engine).get_table_names()
    engine.dispose()
