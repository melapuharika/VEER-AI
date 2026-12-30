"""Database integrity tests: constraints, foreign keys, cascades, rollback, UTC timestamps."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest
from app.database.base import utc_now
from app.models.audit import AuditEvent
from app.models.consent import ConsentRecord
from app.models.profile import UserProfile
from app.models.session import UserSession
from app.models.user import User
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


@pytest.mark.integration
def test_unique_email_constraint(db_session: Session) -> None:
    u1 = User(email="unique@example.com", password_hash="hash1")
    u2 = User(email="unique@example.com", password_hash="hash2")
    db_session.add(u1)
    db_session.commit()

    db_session.add(u2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


@pytest.mark.integration
def test_foreign_key_cascade_and_audit_set_null(db_session: Session) -> None:
    user = User(email="cascade@example.com", password_hash="hash1")
    user.profile = UserProfile(display_name="Cascade User")
    db_session.add(user)
    db_session.flush()

    now = utc_now()
    sess = UserSession(
        user_id=user.id,
        session_token_hash="a" * 64,
        csrf_token_hash="b" * 64,
        expires_at=now + timedelta(hours=1),
        idle_expires_at=now + timedelta(minutes=30),
        last_seen_at=now,
    )
    consent = ConsentRecord(
        user_id=user.id,
        consent_type="privacy_policy",
        policy_version="1.0.0",
        granted=True,
        recorded_at=now,
    )
    audit = AuditEvent(
        user_id=user.id,
        event_type="auth.register",
        outcome="success",
        occurred_at=now,
    )
    db_session.add_all([sess, consent, audit])
    db_session.commit()

    audit_id = audit.id
    user_id = user.id

    db_session.delete(user)
    db_session.commit()
    db_session.expire_all()

    assert (
        db_session.execute(select(UserProfile).where(UserProfile.user_id == user_id)).first()
        is None
    )
    assert (
        db_session.execute(select(UserSession).where(UserSession.user_id == user_id)).first()
        is None
    )
    assert (
        db_session.execute(select(ConsentRecord).where(ConsentRecord.user_id == user_id)).first()
        is None
    )

    preserved_audit = db_session.execute(
        select(AuditEvent).where(AuditEvent.id == audit_id)
    ).scalar_one()
    assert preserved_audit.user_id is None


@pytest.mark.integration
def test_check_constraints_reject_invalid_enums(db_session: Session) -> None:
    bad_user = User(email="rolecheck@example.com", password_hash="hash", role="superadmin")
    db_session.add(bad_user)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    bad_audit = AuditEvent(
        event_type="test.event",
        outcome="maybe",
        occurred_at=utc_now(),
    )
    db_session.add(bad_audit)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


@pytest.mark.integration
def test_transaction_rollback_and_utc_timestamp_roundtrip(db_session: Session) -> None:
    ist_offset = timezone(timedelta(hours=5, minutes=30))
    aware_ist = datetime(2026, 12, 30, 12, 30, 0, tzinfo=ist_offset)
    expected_utc = datetime(2026, 12, 30, 7, 0, 0, tzinfo=UTC)

    user = User(
        email="tz@example.com",
        password_hash="hash",
        last_login_at=aware_ist,
    )
    db_session.add(user)
    db_session.commit()
    db_session.expire_all()

    loaded = db_session.execute(select(User).where(User.email == "tz@example.com")).scalar_one()
    assert loaded.created_at.tzinfo is not None
    assert loaded.created_at.utcoffset() == timedelta(0)
    assert loaded.last_login_at == expected_utc

    # Verify rollback discards uncommitted writes.
    temp = User(email="rollback@example.com", password_hash="hash")
    db_session.add(temp)
    db_session.flush()
    db_session.rollback()
    assert (
        db_session.execute(select(User).where(User.email == "rollback@example.com")).first() is None
    )
