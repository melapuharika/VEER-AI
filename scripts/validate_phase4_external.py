"""Real external validation runner for VEER AI Phase 4 (Tasks 4.V1 - 4.V6).

Zero fabrication: every check either hits the REAL configured external service
and asserts live behavior, or exits non-zero / reports BLOCKED honestly.
Never substitutes SQLite for PostgreSQL 16.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _eicar_fixture() -> bytes:
    # Split literal prevents host AV false positives on repository source files.
    return (
        "X5O!P%@AP[4\\PZX54(P^)7CC)7}$"
        "EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    ).encode("ascii")


def check_postgres() -> bool:
    db_url = os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL", "")
    if not db_url.startswith("postgresql+psycopg://"):
        print("[BLOCKED] PostgreSQL 16: Set TEST_DATABASE_URL=postgresql+psycopg://...")
        return False
    from sqlalchemy import create_engine, text

    try:
        engine = create_engine(db_url, pool_pre_ping=True)
        with engine.connect() as conn:
            ver = str(conn.execute(text("SHOW server_version")).scalar_one())
        engine.dispose()
        if not ver.startswith("16"):
            print(f"[WARN] PostgreSQL version is {ver} (expected 16.x)")
        for cmd in (
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            [sys.executable, "-m", "alembic", "downgrade", "base"],
            [sys.executable, "-m", "alembic", "upgrade", "head"],
        ):
            env = os.environ.copy()
            env["DATABASE_URL"] = db_url
            res = subprocess.run(cmd, cwd=BACKEND_DIR, env=env, capture_output=True, text=True)
            if res.returncode != 0:
                print(f"[FAIL] Alembic {cmd}: {res.stderr.strip()}")
                return False
        print(f"[PASS] PostgreSQL {ver}: connectivity + 0001..0006 upgrade/downgrade/upgrade")
        return True
    except Exception as exc:
        print(f"[FAIL] PostgreSQL 16: {type(exc).__name__}: {exc}")
        return False


def check_ocr() -> bool:
    tess = shutil.which(os.environ.get("OCR_TESSERACT_BINARY", "tesseract"))
    poppler = shutil.which("pdftoppm")
    if not tess:
        print("[BLOCKED] OCR: tesseract binary not found on PATH")
        return False
    langs_proc = subprocess.run(
        [tess, "--list-langs"], shell=False, capture_output=True, text=True, timeout=10, check=False
    )
    langs = {ln.strip().lower() for ln in langs_proc.stdout.splitlines() if ln.strip()}
    has_eng = "eng" in langs
    has_tel = "tel" in langs
    print(f"[INFO] Tesseract langs detected: eng={has_eng}, tel={has_tel}, pdftoppm={bool(poppler)}")
    if not has_eng or not poppler:
        print("[FAIL] OCR: requires 'eng' language pack and 'pdftoppm' on PATH")
        return False
    print("[PASS] OCR: Tesseract + eng + pdftoppm available")
    return True


def check_clamav() -> bool:
    from app.services.malware_scanner import ClamAVDaemonScanner

    host = os.environ.get("CLAMD_HOST", "127.0.0.1")
    port = int(os.environ.get("CLAMD_PORT", "3310"))
    scanner = ClamAVDaemonScanner(host=host, port=port, timeout_seconds=10.0)
    clean = scanner.scan_bytes(b"%PDF-1.7\n% harmless synthetic test\n%%EOF\n")
    if clean.status != "clean":
        print(f"[BLOCKED/FAIL] ClamAV clean scan returned {clean.status}: {clean.message}")
        return False
    inf = scanner.scan_bytes(_eicar_fixture())
    if inf.status != "infected":
        print(f"[FAIL] ClamAV EICAR fixture returned {inf.status}: {inf.message}")
        return False
    print("[PASS] ClamAV daemon: clean=clean, EICAR=infected")
    return True


def check_s3() -> bool:
    from app.core.config import Settings
    from app.services.document_storage import build_document_storage

    if os.environ.get("DOCUMENT_STORAGE_BACKEND") != "s3":
        print("[BLOCKED] S3/MinIO: Set DOCUMENT_STORAGE_BACKEND=s3 and S3_* env vars")
        return False
    try:
        settings = Settings()
        storage = build_document_storage(settings)
        if not storage.health_check():
            print("[FAIL] S3/MinIO: head_bucket health check failed")
            return False
        key = f"validation/{uuid.uuid4()}.pdf"
        payload = b"%PDF-1.7\n% s3 validation probe\n"
        storage.put(key=key, data=payload)
        got = storage.get(key=key, max_bytes=1024)
        assert got == payload, "Downloaded bytes mismatch"
        storage.delete(key=key)
        assert not storage.exists(key=key), "Object still exists after delete"
        print("[PASS] S3/MinIO: private put/get/delete + health_check verified")
        return True
    except Exception as exc:
        print(f"[FAIL] S3/MinIO: {type(exc).__name__}")
        return False


def check_redis() -> bool:
    redis_url = os.environ.get("REDIS_URL", "")
    if not redis_url:
        print("[BLOCKED] Redis (optional): Set REDIS_URL=redis://127.0.0.1:6379/0")
        return False
    import importlib

    from app.core.rate_limit import RedisSlidingWindowRateLimiter

    try:
        redis_mod = importlib.import_module("redis")
        client = redis_mod.Redis.from_url(redis_url, socket_connect_timeout=2, socket_timeout=2)
        limiter = RedisSlidingWindowRateLimiter(client, key_prefix=f"veer:val:{uuid.uuid4().hex[:6]}")
        key = "probe"
        r1 = limiter.check(key, limit=2, window_seconds=5)
        r2 = limiter.check(key, limit=2, window_seconds=5)
        r3 = limiter.check(key, limit=2, window_seconds=5)
        assert r1.allowed and r2.allowed and not r3.allowed
        print("[PASS] Redis: live atomic Lua sliding window enforced")
        return True
    except Exception as exc:
        print(f"[FAIL] Redis: {type(exc).__name__}")
        return False


def main() -> int:
    results = {
        "postgres_16": check_postgres(),
        "tesseract_poppler": check_ocr(),
        "clamav": check_clamav(),
        "s3_minio": check_s3(),
        "redis_optional": check_redis(),
    }
    mandatory_ok = all(results[k] for k in ("postgres_16", "tesseract_poppler", "clamav", "s3_minio"))
    print(f"SUMMARY={results}")
    return 0 if mandatory_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
