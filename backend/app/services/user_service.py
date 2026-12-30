"""User profile and consent management service (strictly scoped to authenticated user)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.constants import (
    AUDIT_USER_CONSENT_RECORDED,
    AUDIT_USER_PREFERENCES_UPDATED,
    AUDIT_USER_PROFILE_UPDATED,
)
from app.core.exceptions import AppError, NotFoundError
from app.database.base import utc_now
from app.models.audit import AuditEvent
from app.models.consent import ConsentRecord
from app.models.preference import UserPreference
from app.models.profile import UserProfile
from app.models.user import User
from app.repositories.audit_repo import AuditRepository
from app.repositories.consent_repo import ConsentRepository
from app.repositories.preference_repo import PreferenceRepository
from app.repositories.user_repo import UserRepository
from app.schemas.consent import ConsentCreateRequest
from app.schemas.preferences import UserPreferencesUpdateRequest
from app.schemas.user import UserProfileUpdateRequest
from app.services.audit_service import AuditService


class UserService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._users = UserRepository(db)
        self._preferences = PreferenceRepository(db)
        self._consents = ConsentRepository(db)
        self._audit_repo = AuditRepository(db)
        self._audit = AuditService(db)

    def get_user(self, current_user: User) -> User:
        user = self._users.get_by_id(current_user.id)
        if user is None:
            raise NotFoundError("User not found.")
        return user

    def update_profile(
        self,
        *,
        current_user: User,
        payload: UserProfileUpdateRequest,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> User:
        user = self.get_user(current_user)
        profile = user.profile
        if profile is None:
            profile = UserProfile(
                user_id=user.id,
                display_name=payload.display_name or user.email.split("@", 1)[0],
                preferred_language=payload.preferred_language or "en",
                timezone=payload.timezone or "UTC",
            )
            user.profile = profile
            self._db.add(profile)

        updated_fields: list[str] = []
        if payload.display_name is not None:
            profile.display_name = payload.display_name
            updated_fields.append("display_name")
        if payload.preferred_language is not None:
            profile.preferred_language = payload.preferred_language
            updated_fields.append("preferred_language")
        if payload.timezone is not None:
            profile.timezone = payload.timezone
            updated_fields.append("timezone")

        if updated_fields:
            self._audit.record(
                event_type=AUDIT_USER_PROFILE_UPDATED,
                outcome="success",
                user_id=user.id,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={"updated_fields": updated_fields},
            )
            self._db.commit()
            refreshed = self._users.get_by_id(user.id)
            if refreshed is None:
                raise AppError("Failed to reload updated user profile.")
            return refreshed

        return user

    def list_consents(self, current_user: User) -> list[ConsentRecord]:
        return self._consents.list_for_user(current_user.id)

    def list_consent_history(
        self,
        current_user: User,
        *,
        consent_type: str | None = None,
        granted: bool | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ConsentRecord], int]:
        offset = (page - 1) * page_size
        return self._consents.list_history_for_user(
            current_user.id,
            consent_type=consent_type,
            granted=granted,
            offset=offset,
            limit=page_size,
        )

    def list_activity(
        self,
        current_user: User,
        *,
        event_type: str | None = None,
        outcome: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AuditEvent], int]:
        offset = (page - 1) * page_size
        return self._audit_repo.list_for_user(
            current_user.id,
            event_type=event_type,
            outcome=outcome,
            offset=offset,
            limit=page_size,
        )

    def get_preferences(self, current_user: User) -> UserPreference:
        prefs, created = self._preferences.get_or_create_defaults(current_user.id)
        if created:
            self._db.commit()
            self._db.refresh(prefs)
        return prefs

    def update_preferences(
        self,
        *,
        current_user: User,
        payload: UserPreferencesUpdateRequest,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> UserPreference:
        prefs, created = self._preferences.get_or_create_defaults(current_user.id)
        updated_fields: list[str] = []
        for field_name in payload.model_fields_set:
            value = getattr(payload, field_name)
            if value is not None and getattr(prefs, field_name) != value:
                setattr(prefs, field_name, value)
                updated_fields.append(field_name)

        if updated_fields:
            self._audit.record(
                event_type=AUDIT_USER_PREFERENCES_UPDATED,
                outcome="success",
                user_id=current_user.id,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={"updated_fields": updated_fields},
            )
            self._db.commit()
            self._db.refresh(prefs)
        elif created:
            self._db.commit()
            self._db.refresh(prefs)

        return prefs

    def record_consent(
        self,
        *,
        current_user: User,
        payload: ConsentCreateRequest,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> ConsentRecord:
        record = self._consents.add(
            user_id=current_user.id,
            consent_type=payload.consent_type,
            policy_version=payload.policy_version,
            granted=payload.granted,
            recorded_at=utc_now(),
            source="web",
        )
        self._audit.record(
            event_type=AUDIT_USER_CONSENT_RECORDED,
            outcome="success",
            user_id=current_user.id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={
                "consent_type": payload.consent_type,
                "policy_version": payload.policy_version,
                "granted": payload.granted,
            },
        )
        self._db.commit()
        self._db.refresh(record)
        return record
