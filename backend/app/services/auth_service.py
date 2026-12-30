"""Authentication and opaque session lifecycle service."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.constants import (
    AUDIT_AUTH_LOGIN,
    AUDIT_AUTH_LOGOUT,
    AUDIT_AUTH_REGISTER,
    AUDIT_AUTH_SESSION_REVOKED,
    AUDIT_AUTH_SESSIONS_REVOKED_OTHERS,
    CURRENT_POLICY_VERSION,
)
from app.core.exceptions import AppError, AuthenticationError, ConflictError, NotFoundError
from app.database.base import utc_now
from app.models.session import UserSession
from app.models.user import User
from app.repositories.consent_repo import ConsentRepository
from app.repositories.session_repo import SessionRepository
from app.repositories.user_repo import UserRepository
from app.security.csrf import issue_csrf_token
from app.security.password import PasswordService
from app.security.session import (
    generate_opaque_token,
    hash_csrf_token,
    hash_session_token,
)
from app.services.audit_service import AuditService


@dataclass(frozen=True)
class AuthenticatedSession:
    user: User
    session: UserSession
    raw_session_token: str
    raw_csrf_token: str


class AuthService:
    """Implements registration, authentication, session creation, validation, and revocation."""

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
        self._sessions = SessionRepository(db)
        self._consents = ConsentRepository(db)
        self._audit = AuditService(db)

    def _create_session_for_user(
        self,
        user: User,
        *,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> tuple[UserSession, str, str]:
        now = utc_now()
        raw_session_token = generate_opaque_token(32)
        raw_csrf_token = issue_csrf_token(self._settings)
        expires_at = now + timedelta(seconds=self._settings.session_absolute_ttl_seconds)
        idle_expires_at = now + timedelta(seconds=self._settings.session_idle_ttl_seconds)

        session_record = self._sessions.create(
            user_id=user.id,
            session_token_hash=hash_session_token(self._settings, raw_session_token),
            csrf_token_hash=hash_csrf_token(self._settings, raw_csrf_token),
            expires_at=expires_at,
            idle_expires_at=idle_expires_at,
            now=now,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
        )
        return session_record, raw_session_token, raw_csrf_token

    def register(
        self,
        *,
        email: str,
        password: str,
        display_name: str,
        accept_terms: bool,
        accept_privacy: bool,
        acknowledge_ai_disclaimer: bool,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> AuthenticatedSession:
        normalized_email = email.strip().lower()
        existing = self._users.get_by_email(normalized_email)
        if existing is not None:
            self._audit.record_and_commit(
                event_type=AUDIT_AUTH_REGISTER,
                outcome="failure",
                user_id=None,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={"reason": "email_already_registered"},
            )
            raise ConflictError(
                "An account with this email address already exists.",
                code="email_already_exists",
            )

        now = utc_now()
        password_hash = self._password_service.hash_password(password)

        try:
            user = self._users.create_with_profile(
                email=normalized_email,
                password_hash=password_hash,
                display_name=display_name,
                role="user",
            )
            self._users.update_last_login(user, now)

            for consent_type, granted in (
                ("terms_of_service", accept_terms),
                ("privacy_policy", accept_privacy),
                ("ai_disclaimer", acknowledge_ai_disclaimer),
            ):
                self._consents.add(
                    user_id=user.id,
                    consent_type=consent_type,
                    policy_version=CURRENT_POLICY_VERSION,
                    granted=granted,
                    recorded_at=now,
                    source="web",
                )

            session_record, raw_session_token, raw_csrf_token = self._create_session_for_user(
                user,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
            )

            self._audit.record(
                event_type=AUDIT_AUTH_REGISTER,
                outcome="success",
                user_id=user.id,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={"role": user.role},
            )
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            self._audit.record_and_commit(
                event_type=AUDIT_AUTH_REGISTER,
                outcome="failure",
                user_id=None,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={"reason": "integrity_conflict"},
            )
            raise ConflictError(
                "An account with this email address already exists.",
                code="email_already_exists",
            ) from exc

        loaded_user = self._users.get_by_id(user.id)
        if loaded_user is None:
            raise AppError("Failed to reload user record.")
        return AuthenticatedSession(
            user=loaded_user,
            session=session_record,
            raw_session_token=raw_session_token,
            raw_csrf_token=raw_csrf_token,
        )

    def login(
        self,
        *,
        email: str,
        password: str,
        existing_raw_session_token: str | None,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> AuthenticatedSession:
        normalized_email = email.strip().lower()
        user = self._users.get_by_email(normalized_email)

        if user is None:
            # Equalize timing to resist user enumeration.
            self._password_service.verify_dummy(password)
            self._audit.record_and_commit(
                event_type=AUDIT_AUTH_LOGIN,
                outcome="failure",
                user_id=None,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={"reason": "invalid_credentials"},
            )
            raise AuthenticationError("Invalid email or password.", code="invalid_credentials")

        if not self._password_service.verify_password(password, user.password_hash):
            self._audit.record_and_commit(
                event_type=AUDIT_AUTH_LOGIN,
                outcome="failure",
                user_id=user.id,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={"reason": "invalid_credentials"},
            )
            raise AuthenticationError("Invalid email or password.", code="invalid_credentials")

        if not user.is_active:
            self._audit.record_and_commit(
                event_type=AUDIT_AUTH_LOGIN,
                outcome="denied",
                user_id=user.id,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={"reason": "account_inactive"},
            )
            raise AuthenticationError("Invalid email or password.", code="invalid_credentials")

        now = utc_now()

        # Rotate any pre-existing session cookie on login to prevent session fixation.
        if existing_raw_session_token:
            old_hash = hash_session_token(self._settings, existing_raw_session_token)
            old_session = self._sessions.get_by_token_hash(old_hash)
            if old_session is not None and old_session.revoked_at is None:
                self._sessions.revoke(old_session, when=now, reason="rotated_on_login")

        rehashed = False
        if self._password_service.needs_rehash(user.password_hash):
            self._users.update_password_hash(user, self._password_service.hash_password(password))
            rehashed = True

        self._users.update_last_login(user, now)
        session_record, raw_session_token, raw_csrf_token = self._create_session_for_user(
            user,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
        )

        self._audit.record(
            event_type=AUDIT_AUTH_LOGIN,
            outcome="success",
            user_id=user.id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={"rehashed": rehashed},
        )
        self._db.commit()

        loaded_user = self._users.get_by_id(user.id)
        if loaded_user is None:
            raise AppError("Failed to reload user record.")
        return AuthenticatedSession(
            user=loaded_user,
            session=session_record,
            raw_session_token=raw_session_token,
            raw_csrf_token=raw_csrf_token,
        )

    def validate_active_session(self, raw_session_token: str) -> UserSession | None:
        token_hash = hash_session_token(self._settings, raw_session_token)
        record = self._sessions.get_by_token_hash(token_hash)
        if record is None:
            return None

        now = utc_now()
        if record.revoked_at is not None:
            return None
        if record.expires_at <= now:
            self._sessions.revoke(record, when=now, reason="absolute_expired")
            self._db.commit()
            return None
        if record.idle_expires_at <= now:
            self._sessions.revoke(record, when=now, reason="idle_expired")
            self._db.commit()
            return None

        # Slide idle expiration only when meaningful time elapsed (reduces write amplification).
        if (now - record.last_seen_at).total_seconds() >= 60:
            record.last_seen_at = now
            new_idle = now + timedelta(seconds=self._settings.session_idle_ttl_seconds)
            record.idle_expires_at = min(new_idle, record.expires_at)
            self._db.add(record)
            self._db.commit()

        return record

    def rotate_session_csrf(self, session_record: UserSession) -> str:
        raw_csrf = issue_csrf_token(self._settings)
        session_record.csrf_token_hash = hash_csrf_token(self._settings, raw_csrf)
        self._db.add(session_record)
        self._db.commit()
        return raw_csrf

    def logout(
        self,
        session_record: UserSession,
        *,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> None:
        now = utc_now()
        self._sessions.revoke(session_record, when=now, reason="user_logout")
        self._audit.record(
            event_type=AUDIT_AUTH_LOGOUT,
            outcome="success",
            user_id=session_record.user_id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={"reason": "user_logout"},
        )
        self._db.commit()

    def list_sessions(
        self,
        *,
        user_id: uuid.UUID,
        include_revoked: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[UserSession], int]:
        offset = (page - 1) * page_size
        return self._sessions.list_for_user(
            user_id,
            now=utc_now(),
            include_revoked=include_revoked,
            offset=offset,
            limit=page_size,
        )

    def revoke_session_by_id(
        self,
        *,
        current_session: UserSession,
        target_session_id: uuid.UUID,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> bool:
        """Revoke a session owned by the caller. Returns True if caller revoked itself."""
        target = self._sessions.get_by_id_for_user(target_session_id, current_session.user_id)
        if target is None:
            # Return 404 for both nonexistent and cross-user IDs to prevent enumeration.
            raise NotFoundError("Session was not found.")

        is_current = target.id == current_session.id
        if target.revoked_at is None:
            now = utc_now()
            self._sessions.revoke(target, when=now, reason="user_revoked_session")
            self._audit.record(
                event_type=AUDIT_AUTH_SESSION_REVOKED,
                outcome="success",
                user_id=current_session.user_id,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={
                    "target_session_id": str(target.id),
                    "revoked_current": is_current,
                },
            )
            self._db.commit()
        return is_current

    def revoke_other_sessions(
        self,
        *,
        current_session: UserSession,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> int:
        now = utc_now()
        revoked_count = self._sessions.revoke_others_for_user(
            current_session.user_id,
            keep_session_id=current_session.id,
            when=now,
            reason="user_revoked_other_sessions",
        )
        self._audit.record(
            event_type=AUDIT_AUTH_SESSIONS_REVOKED_OTHERS,
            outcome="success",
            user_id=current_session.user_id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={"revoked_count": revoked_count},
        )
        self._db.commit()
        return revoked_count
