"""Real external validation runner for VEER AI Phase 4 (Part C / Part D).

Zero fabrication: every check either hits the REAL configured external service
and verifies live behavior, or exits non-zero / reports BLOCKED honestly.
Never substitutes SQLite for PostgreSQL 16 and never claims OCR PASS from
binary presence alone.
"""

from __future__ import annotations

import hashlib
import importlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import uuid
import zlib
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Minimal 5x7 uppercase bitmap glyphs for generating synthetic English PNG fixture
# in pure stdlib (no Pillow dependency required).
_GLYPHS_5X7: dict[str, tuple[str, ...]] = {
    "V": ("10001", "10001", "10001", "10001", "01010", "01010", "00100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def _eicar_fixture() -> bytes:
    # Split literal prevents host AV false positives on repository source files.
    prefix = "X5O!P%@AP[4\\PZX54(P^)7CC)7}$"
    suffix = "EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    return (prefix + suffix).encode("ascii")


def _resolve_executable(raw_name: str) -> Path | None:
    """Resolve an executable path safely and verify it points to a regular file."""
    candidate = Path(raw_name)
    if candidate.is_absolute():
        resolved = candidate.resolve()
        return resolved if resolved.is_file() else None
    found = shutil.which(raw_name)
    if not found:
        return None
    resolved = Path(found).resolve()
    return resolved if resolved.is_file() else None


def _resolve_poppler() -> Path | None:
    found = _resolve_executable("pdftoppm")
    if found is not None:
        return found
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return None
    winget_dir = Path(local_app_data) / "Microsoft" / "WinGet" / "Packages"
    if not winget_dir.is_dir():
        return None
    for match in winget_dir.glob("oschwartz10612.Poppler*/**/pdftoppm.exe"):
        resolved = match.resolve()
        if resolved.is_file():
            return resolved
    return None


def _render_english_test_png(text: str = "VEER AI", scale: int = 8, pad: int = 24) -> bytes:
    """Build a crisp grayscale synthetic PNG fixture using stdlib zlib + struct."""
    cols = len(text) * 6 - 1
    width = cols * scale + pad * 2
    height = 7 * scale + pad * 2
    rows: list[bytes] = []
    for y in range(height):
        row = bytearray([0])  # PNG filter type 0 (None)
        gy = (y - pad) // scale
        for x in range(width):
            gx_total = (x - pad) // scale
            char_idx = gx_total // 6
            gx = gx_total % 6
            is_ink = False
            if 0 <= gy < 7 and 0 <= gx < 5 and 0 <= char_idx < len(text):
                glyph = _GLYPHS_5X7.get(text[char_idx])
                if glyph is not None and glyph[gy][gx] == "1":
                    is_ink = True
            row.append(0 if is_ink else 255)
        rows.append(bytes(row))

    def _chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    raw = zlib.compress(b"".join(rows), level=6)
    return (
        b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", raw) + _chunk(b"IEND", b"")
    )


def _build_valid_minimal_pdf() -> bytes:
    """Construct a byte-accurate minimal 1-page PDF (exact xref offsets)."""
    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 100] "
        b"/Resources << >> >>\nendobj\n",
    ]
    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)
    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(buf)


def check_postgres() -> str:
    """Validate PostgreSQL 16.x using an isolated disposable validation database only."""
    db_url = os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL", "")
    if not db_url.startswith("postgresql+psycopg://"):
        print("[BLOCKED] PostgreSQL 16: Set TEST_DATABASE_URL=postgresql+psycopg://...")
        return "BLOCKED"
    python_bin = _resolve_executable(sys.executable)
    if python_bin is None:
        print("[FAIL] PostgreSQL 16: Unable to resolve Python executable for Alembic.")
        return "FAIL"
    from sqlalchemy import create_engine, inspect, text

    engine = None
    try:
        engine = create_engine(db_url, pool_pre_ping=True)
        with engine.connect() as conn:
            ver = str(conn.execute(text("SHOW server_version")).scalar_one())
        if not ver.startswith("16."):
            print(f"[FAIL] PostgreSQL version is {ver}; strict acceptance requires 16.x")
            return "FAIL"

        for alembic_args in (
            ("upgrade", "head"),
            ("downgrade", "base"),
            ("upgrade", "head"),
        ):
            cmd = [str(python_bin), "-m", "alembic", *alembic_args]
            env = os.environ.copy()
            env["DATABASE_URL"] = db_url
            # Executable is resolved and verified; fixed argv, shell=False, explicit timeout.
            res = subprocess.run(  # noqa: S603
                cmd,
                cwd=BACKEND_DIR,
                env=env,
                shell=False,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            if res.returncode != 0:
                safe_err = res.stderr.replace(db_url, "<REDACTED_DB_URL>").strip()[:300]
                print(f"[FAIL] Alembic {alembic_args} (rc={res.returncode}): {safe_err}")
                return "FAIL"

        expected_tables = {
            "users",
            "user_profiles",
            "user_sessions",
            "consent_records",
            "audit_events",
            "user_preferences",
            "verification_tokens",
            "data_exports",
            "medical_documents",
        }
        pg_inspector = inspect(engine)
        actual_tables = set(pg_inspector.get_table_names())
        missing = expected_tables - actual_tables
        if missing:
            print(f"[FAIL] PostgreSQL 16 missing expected tables: {sorted(missing)}")
            return "FAIL"
        ver_cols = pg_inspector.get_columns("alembic_version")
        ver_col = next((col for col in ver_cols if col["name"] == "version_num"), None)
        ver_len = getattr(ver_col["type"], "length", None) if ver_col is not None else None
        if not (isinstance(ver_len, int) and ver_len >= 128):
            print(f"[FAIL] PostgreSQL 16 alembic_version.version_num length is {ver_len} (< 128)")
            return "FAIL"
        print(
            f"[PASS] PostgreSQL {ver}: connectivity + 0001..0006 cycle + "
            f"alembic_version VARCHAR({ver_len}) + schema verified"
        )
        return "PASS"
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"[FAIL] PostgreSQL 16: {type(exc).__name__}")
        return "FAIL"
    except Exception as exc:
        print(f"[FAIL] PostgreSQL 16: {type(exc).__name__}")
        return "FAIL"
    finally:
        if engine is not None:
            engine.dispose()


def check_ocr() -> str:
    tess_path = _resolve_executable(os.environ.get("OCR_TESSERACT_BINARY", "tesseract"))
    poppler_path = _resolve_poppler()
    if tess_path is None:
        print("[BLOCKED] OCR: tesseract binary not found on PATH")
        return "BLOCKED"
    if poppler_path is None:
        print("[BLOCKED] OCR: pdftoppm (Poppler) not found")
        return "BLOCKED"

    try:
        # Executable is resolved and verified; fixed argv, shell=False, explicit timeout.
        langs_proc = subprocess.run(  # noqa: S603
            [str(tess_path), "--list-langs"],
            shell=False,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"[FAIL] OCR: failed to query Tesseract languages ({type(exc).__name__})")
        return "FAIL"
    if langs_proc.returncode != 0:
        print("[FAIL] OCR: Tesseract --list-langs exited with a non-zero status")
        return "FAIL"

    langs = {ln.strip().lower() for ln in langs_proc.stdout.splitlines() if ln.strip()}
    has_eng = "eng" in langs
    has_tel = "tel" in langs
    print(f"[INFO] Tesseract langs detected: eng={has_eng}, tel={has_tel}, pdftoppm=True")
    if not (has_eng and has_tel):
        print("[FAIL] OCR: both mandatory language packs ('eng' and 'tel') are required")
        return "FAIL"

    from app.services.ocr_provider import TesseractOCRProvider

    # Verify Poppler live PDF -> PNG rasterization on a byte-accurate synthetic PDF.
    with tempfile.TemporaryDirectory(prefix="veer_val_ocr_") as tmp:
        tmp_dir = Path(tmp)
        pdf_path = tmp_dir / "synthetic.pdf"
        out_prefix = tmp_dir / "page"
        pdf_path.write_bytes(_build_valid_minimal_pdf())
        try:
            # Executable is resolved and verified; fixed argv, shell=False, explicit timeout.
            pop_proc = subprocess.run(  # noqa: S603
                [str(poppler_path), "-png", "-r", "72", str(pdf_path), str(out_prefix)],
                shell=False,
                capture_output=True,
                timeout=15,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"[FAIL] OCR: pdftoppm conversion failed ({type(exc).__name__})")
            return "FAIL"
        rendered = tmp_dir / "page-1.png"
        if pop_proc.returncode != 0 or not rendered.is_file():
            print("[FAIL] OCR: pdftoppm failed to produce a valid PNG from synthetic PDF")
            return "FAIL"

    # Run real English OCR processing against synthetic PNG fixture.
    eng_provider = TesseractOCRProvider(binary_path=str(tess_path), languages="eng")
    eng_res = eng_provider.extract_text(
        content_type="image/png", data=_render_english_test_png("VEER AI")
    )
    if eng_res.status != "completed" or not eng_res.extracted_text:
        print(f"[FAIL] OCR (eng): processing returned {eng_res.status}/{eng_res.error_code}")
        return "FAIL"
    if "VEER" not in eng_res.extracted_text.upper():
        print("[FAIL] OCR (eng): extracted text did not match expected synthetic fixture")
        return "FAIL"

    # Require a genuine Telugu synthetic fixture to claim Telugu OCR PASS.
    tel_fixture_env = os.environ.get("VEER_TELUGU_OCR_FIXTURE", "")
    tel_expected = os.environ.get("VEER_TELUGU_OCR_EXPECTED", "")
    if not tel_fixture_env or not tel_expected:
        print(
            "[BLOCKED] OCR (tel): English OCR PASS; set VEER_TELUGU_OCR_FIXTURE and "
            "VEER_TELUGU_OCR_EXPECTED to verify real Telugu text extraction"
        )
        return "BLOCKED"
    tel_path = Path(tel_fixture_env)
    if not tel_path.is_file():
        print("[FAIL] OCR (tel): configured VEER_TELUGU_OCR_FIXTURE path does not exist")
        return "FAIL"
    tel_size = tel_path.stat().st_size
    if tel_size <= 0 or tel_size > 10 * 1024 * 1024:
        print("[FAIL] OCR (tel): fixture size must be between 1 byte and 10 MiB")
        return "FAIL"
    tel_provider = TesseractOCRProvider(binary_path=str(tess_path), languages="tel")
    tel_res = tel_provider.extract_text(content_type="image/png", data=tel_path.read_bytes())
    if tel_res.status != "completed" or not tel_res.extracted_text:
        print(f"[FAIL] OCR (tel): processing returned {tel_res.status}/{tel_res.error_code}")
        return "FAIL"
    if tel_expected not in tel_res.extracted_text:
        print("[FAIL] OCR (tel): extracted text did not contain expected Telugu substring")
        return "FAIL"

    print("[PASS] OCR: real Poppler conversion + English and Telugu OCR processing verified")
    return "PASS"


def check_clamav() -> str:
    from app.services.malware_scanner import ClamAVDaemonScanner

    host = os.environ.get("CLAMD_HOST", "127.0.0.1")
    try:
        port = int(os.environ.get("CLAMD_PORT", "3310"))
    except ValueError:
        print("[FAIL] ClamAV: CLAMD_PORT must be an integer")
        return "FAIL"
    scanner = ClamAVDaemonScanner(host=host, port=port, timeout_seconds=10.0)
    clean = scanner.scan_bytes(_build_valid_minimal_pdf())
    if clean.status == "scan_unavailable":
        print(f"[BLOCKED] ClamAV daemon unreachable: {clean.message}")
        return "BLOCKED"
    if clean.status != "clean":
        print(f"[FAIL] ClamAV clean scan returned {clean.status}: {clean.message}")
        return "FAIL"
    inf = scanner.scan_bytes(_eicar_fixture())
    if inf.status != "infected":
        print(f"[FAIL] ClamAV EICAR fixture returned {inf.status}: {inf.message}")
        return "FAIL"
    print("[PASS] ClamAV daemon: clean=clean, EICAR=infected")
    return "PASS"


def check_s3() -> str:
    from app.core.config import Settings
    from app.services.document_storage import build_document_storage

    if os.environ.get("DOCUMENT_STORAGE_BACKEND") != "s3":
        print("[BLOCKED] S3/MinIO: Set DOCUMENT_STORAGE_BACKEND=s3 and S3_* env vars")
        return "BLOCKED"
    storage = None
    key = f"validation/{uuid.uuid4()}.pdf"
    uploaded = False
    status = "FAIL"
    try:
        settings = Settings()
        storage = build_document_storage(settings)
        if not storage.health_check():
            print("[FAIL] S3/MinIO: head_bucket health check failed")
        else:
            payload = _build_valid_minimal_pdf()
            expected_sha256 = hashlib.sha256(payload).hexdigest()
            storage.put(key=key, data=payload)
            uploaded = True
            got = storage.get(key=key, max_bytes=4096)
            got_sha256 = hashlib.sha256(got).hexdigest()
            if got != payload or got_sha256 != expected_sha256:
                print("[FAIL] S3/MinIO: downloaded bytes or SHA-256 mismatch")
            else:
                print("[PASS] S3/MinIO: private put/get/sha256/health_check verified")
                status = "PASS"
    except Exception as exc:
        print(f"[FAIL] S3/MinIO: {type(exc).__name__}")
        status = "FAIL"
    finally:
        if storage is not None and uploaded:
            try:
                storage.delete(key=key)
                if storage.exists(key=key):
                    print("[FAIL] S3/MinIO: cleanup failed; probe object still exists")
                    status = "FAIL"
            except Exception as exc:
                print(f"[FAIL] S3/MinIO: cleanup raised {type(exc).__name__}")
                status = "FAIL"
    return status


def check_redis() -> str:
    redis_url = os.environ.get("REDIS_URL", "")
    if not redis_url:
        print("[NOT APPLICABLE] Redis (optional): unset; single-process memory fallback active")
        return "NOT APPLICABLE"
    from app.core.rate_limit import RedisSlidingWindowRateLimiter

    try:
        redis_mod = importlib.import_module("redis")
        client = redis_mod.Redis.from_url(redis_url, socket_connect_timeout=2, socket_timeout=2)
        limiter = RedisSlidingWindowRateLimiter(
            client, key_prefix=f"veer:val:{uuid.uuid4().hex[:6]}"
        )
        key = "probe"
        r1 = limiter.check(key, limit=2, window_seconds=5)
        r2 = limiter.check(key, limit=2, window_seconds=5)
        r3 = limiter.check(key, limit=2, window_seconds=5)
        if not (r1.allowed and r2.allowed and not r3.allowed):
            print("[FAIL] Redis: sliding-window rate limit check failed")
            return "FAIL"
        print("[PASS] Redis (optional): live atomic Lua sliding window enforced")
        return "PASS"
    except Exception as exc:
        print(f"[FAIL] Redis (optional): {type(exc).__name__}")
        return "FAIL"


def main() -> int:
    results = {
        "postgres_16": check_postgres(),
        "tesseract_poppler_ocr": check_ocr(),
        "clamav": check_clamav(),
        "s3_minio": check_s3(),
        "redis_optional": check_redis(),
    }
    mandatory_keys = ("postgres_16", "tesseract_poppler_ocr", "clamav", "s3_minio")
    mandatory_ok = all(results[k] == "PASS" for k in mandatory_keys)
    print(f"SUMMARY={results}")
    return 0 if mandatory_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
