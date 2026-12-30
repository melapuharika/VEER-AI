"""Authentication request and response schemas."""

from __future__ import annotations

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
