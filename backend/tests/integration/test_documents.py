"""Integration and security tests for Phase 4 document pipeline, quarantine gate & migrations."""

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
from app.services.malware_scanner import MalwareScanner, MalwareScanResult
from app.services.ocr_provider import OCRProvider, OCRResult
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect

PDF_SAMPLE = b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"
PNG_SAMPLE = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
JPEG_SAMPLE = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"


class StubScanner:
    def __init__(self, status: str = "clean", marker: bytes | None = None) -> None:
        self.name = "stub_av"
        self._status = status
        self._marker = marker

    def scan_bytes(self, data: bytes) -> MalwareScanResult:
        if self._marker is not None and self._marker in data:
            return MalwareScanResult(
                status="infected",
                provider=self.name,
                signature="Eicar-Test-Signature",
                message="Infected",
            )
        return MalwareScanResult(
            status=self._status,  # type: ignore[arg-type]
            provider=self.name,
            signature=None,
            message=self._status,
        )


class StubOCR:
    def __init__(self, text: str = "Extracted WBC 6.2") -> None:
        self.name = "stub_ocr"
        self.calls = 0
        self._text = text

    def extract_text(self, *, content_type: str, data: bytes) -> OCRResult:
        _ = (content_type, data)
        self.calls += 1
        return OCRResult(
            status="completed",
            provider=self.name,
            extracted_text=self._text,
            confidence=None,
            page_count=1,
            error_code=None,
            message="ok",
        )


def _build_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    max_upload_bytes: int = 1024 * 1024,
    scanner: MalwareScanner | None = None,
    ocr: OCRProvider | None = None,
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
        malware_scanner=scanner,
        ocr_provider=ocr,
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
def test_document_upload_fail_closed_defaults_and_isolation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, quarantine_dir = _build_client(tmp_path, monkeypatch, max_upload_bytes=2048)

    # 1. Unauthenticated denied (401)
    assert client.get("/api/v1/documents").status_code == 401
    assert client.get("/api/v1/documents/capabilities").status_code == 401

    csrf_a = _register_and_get_csrf(client, "alice.docs@example.com", "P8#vK3mQ9xT2rW!")
    auth_a = {"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": csrf_a}

    caps = client.get("/api/v1/documents/capabilities")
    assert caps.status_code == 200
    assert caps.json()["malware_scanner_provider"] == "disabled"
    assert caps.json()["ocr_provider"] == "disabled"
    assert caps.json()["storage_backend"] == "local"
    assert "bucket" not in caps.text.lower()

    # Missing CSRF rejected (403)
    assert (
        client.post(
            "/api/v1/documents",
            headers={"Origin": "http://127.0.0.1:5173", "Content-Type": "application/pdf"},
            content=PDF_SAMPLE,
        ).status_code
        == 403
    )

    # Missing consent rejected (403)
    no_consent = client.post(
        "/api/v1/documents",
        headers={**auth_a, "Content-Type": "application/pdf"},
        content=PDF_SAMPLE,
    )
    assert no_consent.status_code == 403
    assert no_consent.json()["error"]["code"] == "consent_required"

    _grant_health_data_consent(client, csrf_a)

    # Spoofed, empty, oversize rejected
    assert (
        client.post(
            "/api/v1/documents",
            headers={
                **auth_a,
                "Content-Type": "application/pdf",
                "X-Document-Filename": "fake.pdf",
            },
            content=b"MZ-not-a-pdf",
        ).status_code
        == 415
    )
    assert (
        client.post(
            "/api/v1/documents",
            headers={**auth_a, "Content-Type": "application/pdf"},
            content=b"",
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/documents",
            headers={**auth_a, "Content-Type": "application/pdf"},
            content=PDF_SAMPLE + b"A" * 3000,
        ).status_code
        == 413
    )

    # Valid upload stays QUARANTINED when scanner is disabled (fail-closed)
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
    assert doc_pdf["malware_status"] == "scan_unavailable"
    assert doc_pdf["download_allowed"] is False
    assert doc_pdf["ocr_status"] == "deferred"
    assert doc_pdf["sha256_hex"] == hashlib.sha256(PDF_SAMPLE).hexdigest()
    assert "storage_key" not in doc_pdf
    assert "ocr_extracted_text" not in doc_pdf

    # Download & OCR withheld while quarantined
    doc_id = doc_pdf["id"]
    assert client.get(f"/api/v1/documents/{doc_id}/download").status_code == 403
    assert client.get(f"/api/v1/documents/{doc_id}/ocr").status_code == 403

    # PNG and JPEG uploads accepted too
    assert (
        client.post(
            "/api/v1/documents",
            headers={**auth_a, "Content-Type": "image/png", "X-Document-Filename": "xray.png"},
            content=PNG_SAMPLE,
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/documents",
            headers={**auth_a, "Content-Type": "image/jpeg", "X-Document-Filename": "rx.jpg"},
            content=JPEG_SAMPLE,
        ).status_code
        == 201
    )

    # Bounded retry reaches max_processing_attempts (3) then returns 409
    assert client.post(f"/api/v1/documents/{doc_id}/process", headers=auth_a).status_code == 200
    assert client.post(f"/api/v1/documents/{doc_id}/process", headers=auth_a).status_code == 200
    assert client.post(f"/api/v1/documents/{doc_id}/process", headers=auth_a).status_code == 409

    # Audit metadata hygiene: filename never appears
    activity = client.get("/api/v1/users/me/activity?event_type=document.uploaded&page_size=10")
    assert activity.status_code == 200 and activity.json()["total"] == 3
    for ev in activity.json()["items"]:
        assert "blood_panel" not in str(ev["metadata"])

    # Cross-user isolation
    client_b, _ = _build_client(tmp_path, monkeypatch, max_upload_bytes=2048)
    csrf_b = _register_and_get_csrf(client_b, "bob.docs@example.com", "Q7#mN4kL8xP3vZ!")
    assert client_b.get(f"/api/v1/documents/{doc_id}").status_code == 404
    assert client_b.get(f"/api/v1/documents/{doc_id}/download").status_code == 404
    assert (
        client_b.delete(
            f"/api/v1/documents/{doc_id}",
            headers={"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": csrf_b},
        ).status_code
        == 404
    )

    # Owner deletes PDF -> blob purged
    assert client.delete(f"/api/v1/documents/{doc_id}", headers=auth_a).status_code == 200
    assert client.get(f"/api/v1/documents/{doc_id}").status_code == 404
    assert client.get(f"/api/v1/documents/{uuid.uuid4()}").status_code == 404
    assert len([p for p in quarantine_dir.rglob("*") if p.is_file()]) == 2


@pytest.mark.integration
@pytest.mark.security
def test_clean_scan_ocr_dedup_and_infected_rejection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub_ocr = StubOCR("Hemoglobin 13.8 g/dL")
    client, _ = _build_client(
        tmp_path,
        monkeypatch,
        scanner=StubScanner(status="clean", marker=b"EICAR-FIXTURE"),
        ocr=stub_ocr,
    )
    csrf_a = _register_and_get_csrf(client, "clean.a@example.com", "R9#tK2mQ7xP4vW!")
    auth_a = {"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": csrf_a}
    _grant_health_data_consent(client, csrf_a)

    # 1. Clean PDF passes AV, runs OCR, allows safe attachment download + OCR view
    r1 = client.post(
        "/api/v1/documents",
        headers={**auth_a, "Content-Type": "application/pdf", "X-Document-Filename": "cbc.pdf"},
        content=PDF_SAMPLE,
    )
    assert r1.status_code == 201
    doc1 = r1.json()
    assert doc1["quarantine_status"] == "clean"
    assert doc1["malware_status"] == "clean"
    assert doc1["download_allowed"] is True
    assert doc1["ocr_status"] == "completed"
    assert stub_ocr.calls == 1

    dl = client.get(f"/api/v1/documents/{doc1['id']}/download")
    assert dl.status_code == 200
    assert dl.content == PDF_SAMPLE
    assert dl.headers["cache-control"] == "no-store"
    assert dl.headers["x-content-type-options"] == "nosniff"
    assert "attachment" in dl.headers["content-disposition"]

    ocr_out = client.get(f"/api/v1/documents/{doc1['id']}/ocr")
    assert ocr_out.status_code == 200
    assert ocr_out.json()["extracted_text"] == "Hemoglobin 13.8 g/dL"
    assert "Unverified OCR output" in ocr_out.json()["attribution_notice"]

    # Audit logs must NEVER contain extracted medical text
    act = client.get("/api/v1/users/me/activity?page_size=20")
    assert "Hemoglobin" not in act.text

    # 2. Duplicate hash by SAME user reuses OCR without calling engine again
    r2 = client.post(
        "/api/v1/documents",
        headers={**auth_a, "Content-Type": "application/pdf", "X-Document-Filename": "cbc-dup.pdf"},
        content=PDF_SAMPLE,
    )
    assert r2.status_code == 201 and r2.json()["ocr_status"] == "completed"
    assert stub_ocr.calls == 1

    # 3. Same content hash by DIFFERENT user must NOT reuse User A's cached OCR
    client_b, _ = _build_client(
        tmp_path,
        monkeypatch,
        scanner=StubScanner(status="clean", marker=b"EICAR-FIXTURE"),
        ocr=stub_ocr,
    )
    csrf_b = _register_and_get_csrf(client_b, "clean.b@example.com", "T4#nM8kL2xQ9vZ!")
    auth_b = {"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": csrf_b}
    _grant_health_data_consent(client_b, csrf_b)
    r_b = client_b.post(
        "/api/v1/documents",
        headers={**auth_b, "Content-Type": "application/pdf", "X-Document-Filename": "b.pdf"},
        content=PDF_SAMPLE,
    )
    assert r_b.status_code == 201 and r_b.json()["ocr_status"] == "completed"
    assert stub_ocr.calls == 2

    # 4. Infected fixture is REJECTED, never hits OCR, never downloadable, cannot reprocess
    infected_pdf = PDF_SAMPLE + b"% EICAR-FIXTURE"
    r_inf = client.post(
        "/api/v1/documents",
        headers={**auth_a, "Content-Type": "application/pdf", "X-Document-Filename": "bad.pdf"},
        content=infected_pdf,
    )
    assert r_inf.status_code == 201
    doc_inf = r_inf.json()
    assert doc_inf["quarantine_status"] == "rejected"
    assert doc_inf["malware_status"] == "infected"
    assert doc_inf["ocr_status"] == "rejected"
    assert doc_inf["download_allowed"] is False
    assert stub_ocr.calls == 2
    assert client.get(f"/api/v1/documents/{doc_inf['id']}/download").status_code == 403
    assert client.get(f"/api/v1/documents/{doc_inf['id']}/ocr").status_code == 403
    assert (
        client.post(f"/api/v1/documents/{doc_inf['id']}/process", headers=auth_a).status_code == 409
    )


@pytest.mark.integration
def test_migrations_0005_and_0006_upgrade_downgrade_upgrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = tmp_path / "mig_0006.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    clear_settings_cache()
    backend_root = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_root / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(cfg, "0004_account_lifecycle_and_exports")
    engine = create_engine(db_url)
    try:
        assert "medical_documents" not in inspect(engine).get_table_names()

        command.upgrade(cfg, "0005_medical_documents")
        cols_0005 = {c["name"] for c in inspect(engine).get_columns("medical_documents")}
        assert "malware_status" not in cols_0005

        command.upgrade(cfg, "0006_document_processing_state")
        cols_0006 = {c["name"] for c in inspect(engine).get_columns("medical_documents")}
        assert {
            "malware_status",
            "storage_encrypted",
            "ocr_extracted_text",
            "processing_attempts",
        }.issubset(cols_0006)

        command.downgrade(cfg, "0005_medical_documents")
        cols_back = {c["name"] for c in inspect(engine).get_columns("medical_documents")}
        assert "malware_status" not in cols_back

        command.downgrade(cfg, "0004_account_lifecycle_and_exports")
        assert "medical_documents" not in inspect(engine).get_table_names()

        command.upgrade(cfg, "head")
        assert "malware_status" in {
            c["name"] for c in inspect(engine).get_columns("medical_documents")
        }
    finally:
        engine.dispose()
