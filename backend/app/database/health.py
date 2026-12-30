"""Database connectivity health probe."""

from __future__ import annotations

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.logging import get_logger

logger = get_logger(__name__)


def check_database_health(engine: Engine) -> tuple[bool, str]:
    """Execute a lightweight probe against the configured database."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "ok"
    except SQLAlchemyError as exc:
        logger.warning("database_health_check_failed", error_type=type(exc).__name__)
        return False, "unavailable"
