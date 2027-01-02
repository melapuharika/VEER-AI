"""Account lifecycle service: reversible deactivation and bounded JSON data export."""

from __future__ import annotations

import json
import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.constants import (
    AUDIT_USER_ACCOUNT_DEACTIVATED,
    AUDIT_USER_DATA_EXPORT_CREATED,
    AUDIT_USER_DATA_EXPORT_DELETED,
    AUDIT_USER_DATA_EXPORT_DOWNLOADED,
)
from app.core.exceptions import AppError, AuthenticationError, NotFoundError
from app.database.base import utc_now
from app.models.data_export import DataExport
from app.models.user import User
from app.repositories.audit_repo import AuditRepository
from app.repositories.consent_repo import ConsentRepository
from app.repositories.data_export_repo import DataExportRepository
from app.repositories.preference_repo import PreferenceRepository
from app.repositories.session_repo import SessionRepository
from app.repositories.user_repo import UserRepository
from app.security.password import PasswordService
from app.services.audit_service import AuditService

MAX_EXPORT_BYTES = 2_000_000


class AccountLifecycleService:
    def __init__(
        self,
        *,
        db: Session,
        settings: Settings,
        password_service: PasswordService,
    ) -> None:
        self._db = db
        self._settings = settings
        self._password_service = password_service
        self._users = UserRepository(db)
        self._prefs = PreferenceRepository(db)
        self._consents = ConsentRepository(db)
        self._sessions = SessionRepository(db)
        self._audit_repo = AuditRepository(db)
        self._exports = DataExportRepository(db)
        self._audit = AuditService(db)

    def deactivate_account(
        self,
        *,
        current_user: User,
        current_password: str,
        reason: str | None,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> None:
        user = self._users.get_by_id(current_user.id)
        if user is None or not user.is_active:
            raise AuthenticationError("Account is inactive or unavailable.")

        if not self._password_service.verify_password(current_password, user.password_hash):
            self._audit.record_and_commit(
                event_type=AUDIT_USER_ACCOUNT_DEACTIVATED,
                outcome="failure",
                user_id=user.id,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={"reason": "invalid_current_password"},
            )
            raise AuthenticationError("Current password is incorrect.", code="invalid_credentials")

        now = utc_now()
        user.is_active = False
        user.deactivated_at = now
        user.deactivation_reason = reason or "user_requested"
        self._db.add(user)

        revoked_count = self._sessions.revoke_all_for_user(
            user.id,
            when=now,
            reason="account_deactivated",
        )
        self._audit.record(
            event_type=AUDIT_USER_ACCOUNT_DEACTIVATED,
            outcome="success",
            user_id=user.id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={"revoked_count": revoked_count},
        )
        self._db.commit()

    def create_data_export(
        self,
        *,
        current_user: User,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> DataExport:
        user = self._users.get_by_id(current_user.id)
        if user is None:
            raise NotFoundError("User not found.")

        now = utc_now()
        self._exports.scrub_expired_for_user(user.id, now=now)

        prefs = self._prefs.get_by_user_id(user.id)
        consents = self._consents.list_for_user(user.id, limit=500)
        sessions, _ = self._sessions.list_for_user(
            user.id,
            now=now,
            include_revoked=True,
            offset=0,
            limit=200,
        )
        activities, _ = self._audit_repo.list_for_user(user.id, offset=0, limit=500)

        # Strictly exclude password hashes, token digests, CSRF hashes, IP hashes, and secrets.
        payload: dict[str, Any] = {
            "export_schema_version": "1.0.0",
            "generated_at": now.isoformat(),
            "scope_note": (
                "VEER AI Phase 3 personal account data export. Contains no medical records, "
                "password hashes, session secrets, or internal token digests."
            ),
            "account": {
                "id": str(user.id),
                "email": user.email,
                "role": user.role,
                "is_active": user.is_active,
                "is_verified": user.is_verified,
                "created_at": user.created_at.isoformat(),
                "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
            },
            "profile": (
                {
                    "display_name": user.profile.display_name,
                    "preferred_language": user.profile.preferred_language,
                    "timezone": user.profile.timezone,
                    "updated_at": user.profile.updated_at.isoformat(),
                }
                if user.profile
                else None
            ),
            "preferences": (
                {
                    "date_format": prefs.date_format,
                    "theme": prefs.theme,
                    "reading_density": prefs.reading_density,
                    "email_security_alerts": prefs.email_security_alerts,
                    "email_product_updates": prefs.email_product_updates,
                    "reduce_motion": prefs.reduce_motion,
                    "compact_sidebar": prefs.compact_sidebar,
                    "dashboard_show_activity": prefs.dashboard_show_activity,
                    "dashboard_show_consent_summary": prefs.dashboard_show_consent_summary,
                    "updated_at": prefs.updated_at.isoformat(),
                }
                if prefs
                else None
            ),
            "consents": [
                {
                    "id": str(c.id),
                    "consent_type": c.consent_type,
                    "policy_version": c.policy_version,
                    "granted": c.granted,
                    "source": c.source,
                    "recorded_at": c.recorded_at.isoformat(),
                }
                for c in consents
            ],
            "sessions": [
                {
                    "id": str(s.id),
                    "user_agent": s.user_agent,
                    "created_at": s.created_at.isoformat(),
                    "last_seen_at": s.last_seen_at.isoformat(),
                    "expires_at": s.expires_at.isoformat(),
                    "revoked_at": s.revoked_at.isoformat() if s.revoked_at else None,
                    "revocation_reason": s.revocation_reason,
                }
                for s in sessions
            ],
            "security_activity": [
                {
                    "id": str(a.id),
                    "event_type": a.event_type,
                    "outcome": a.outcome,
                    "request_id": a.request_id,
                    "metadata": a.metadata_json,
                    "occurred_at": a.occurred_at.isoformat(),
                }
                for a in activities
            ],
        }

        serialized = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        byte_size = len(serialized)
        if byte_size > MAX_EXPORT_BYTES:
            raise AppError(
                "Export payload exceeds the maximum allowed Phase 3 size.",
                code="export_too_large",
                status_code=413,
            )

        export = self._exports.create(
            user_id=user.id,
            payload=payload,
            byte_size=byte_size,
            expires_at=now + timedelta(seconds=self._settings.data_export_ttl_seconds),
        )
        self._audit.record(
            event_type=AUDIT_USER_DATA_EXPORT_CREATED,
            outcome="success",
            user_id=user.id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={"export_id": str(export.id), "byte_size": byte_size},
        )
        self._db.commit()
        self._db.refresh(export)
        return export

    def download_data_export(
        self,
        *,
        current_user: User,
        export_id: uuid.UUID,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> dict[str, Any]:
        record = self._exports.get_by_id_for_user(export_id, current_user.id)
        if record is None:
            raise NotFoundError("Data export was not found.")

        now = utc_now()
        if record.status != "ready" or record.expires_at <= now or record.payload_json is None:
            record.status = "expired"
            record.payload_json = None
            record.byte_size = 0
            self._db.add(record)
            self._db.commit()
            raise AppError(
                "This data export has expired. Generate a new export.",
                code="export_expired",
                status_code=410,
            )

        record.downloaded_count += 1
        self._db.add(record)
        payload = record.payload_json
        self._audit.record(
            event_type=AUDIT_USER_DATA_EXPORT_DOWNLOADED,
            outcome="success",
            user_id=current_user.id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={"export_id": str(record.id)},
        )
        self._db.commit()
        return payload

    def delete_data_export(
        self,
        *,
        current_user: User,
        export_id: uuid.UUID,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> None:
        record = self._exports.get_by_id_for_user(export_id, current_user.id)
        if record is None:
            raise NotFoundError("Data export was not found.")

        self._exports.delete(record)
        self._audit.record(
            event_type=AUDIT_USER_DATA_EXPORT_DELETED,
            outcome="success",
            user_id=current_user.id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={"export_id": str(export_id)},
        )
        self._db.commit()
