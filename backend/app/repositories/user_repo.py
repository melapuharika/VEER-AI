"""User and UserProfile repository."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.profile import UserProfile
from app.models.user import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        stmt = select(User).options(joinedload(User.profile)).where(User.id == user_id)
        return self._db.execute(stmt).scalar_one_or_none()

    def get_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        stmt = select(User).options(joinedload(User.profile)).where(User.email == normalized)
        return self._db.execute(stmt).scalar_one_or_none()

    def create_with_profile(
        self,
        *,
        email: str,
        password_hash: str,
        display_name: str,
        role: str = "user",
    ) -> User:
        user = User(
            email=email.strip().lower(),
            password_hash=password_hash,
            is_active=True,
            is_verified=False,
            role=role,
        )
        profile = UserProfile(
            display_name=display_name,
            preferred_language="en",
            timezone="UTC",
        )
        user.profile = profile
        self._db.add(user)
        self._db.flush()
        return user

    def update_last_login(self, user: User, when: datetime) -> None:
        user.last_login_at = when
        self._db.add(user)

    def update_password_hash(self, user: User, password_hash: str) -> None:
        user.password_hash = password_hash
        self._db.add(user)
