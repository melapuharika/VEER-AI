"""Authentication request and response schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.schemas.user import UserResponse
from app.security.password import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH, validate_password_policy


class CSRFTokenResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    csrf_token: str


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)
    display_name: str = Field(min_length=1, max_length=120)
    accept_terms: bool = Field(default=False)
    accept_privacy: bool = Field(default=False)
    acknowledge_ai_disclaimer: bool = Field(default=False)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("display_name")
    @classmethod
    def _clean_display_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Display name cannot be blank.")
        return cleaned

    @model_validator(mode="after")
    def _validate_password_and_consents(self) -> RegisterRequest:
        password_errors = validate_password_policy(self.password, email=str(self.email))
        if password_errors:
            raise ValueError(password_errors[0])
        if not self.accept_terms or not self.accept_privacy or not self.acknowledge_ai_disclaimer:
            raise ValueError(
                "Terms of service, privacy policy, and AI non-diagnostic disclaimer "
                "must all be accepted."
            )
        return self


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class AuthSessionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user: UserResponse
    csrf_token: str
    session_expires_at: datetime


class SessionSummaryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    is_current: bool
    user_agent: str | None = None
    created_at: datetime
    last_seen_at: datetime
    expires_at: datetime
    idle_expires_at: datetime
    revoked_at: datetime | None = None
    revocation_reason: str | None = None


class SessionListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[SessionSummaryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class RevokeSessionsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revoked_count: int
    message: str


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)
    new_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)


class EmailVerificationRequestResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    already_verified: bool
    delivered: bool
    provider: str
    message: str


class TokenConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=20, max_length=256)


class PasswordResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=254)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class PasswordResetConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=20, max_length=256)
    new_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)
