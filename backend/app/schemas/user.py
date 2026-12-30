"""User and profile schemas."""

from __future__ import annotations

import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

_LANGUAGE_RE = re.compile(r"^[a-z]{2}(?:-[A-Z]{2})?$")
_TIMEZONE_RE = re.compile(r"^[A-Za-z0-9_/+:-]{1,64}$")


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    display_name: str
    preferred_language: str
    timezone: str
    updated_at: datetime


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    email: EmailStr
    is_active: bool
    is_verified: bool
    role: str
    last_login_at: datetime | None = None
    created_at: datetime
    profile: UserProfileResponse | None = None


class UserProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    preferred_language: str | None = Field(default=None, min_length=2, max_length=16)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)

    @field_validator("display_name")
    @classmethod
    def _clean_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Display name cannot be blank.")
        return cleaned

    @field_validator("preferred_language")
    @classmethod
    def _validate_language(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not _LANGUAGE_RE.match(value):
            raise ValueError("Preferred language must be a valid tag such as 'en' or 'en-US'.")
        return value

    @field_validator("timezone")
    @classmethod
    def _validate_timezone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not _TIMEZONE_RE.match(value):
            raise ValueError("Invalid timezone format.")
        return value

    @model_validator(mode="after")
    def _reject_explicit_nulls(self) -> UserProfileUpdateRequest:
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null.")
        return self
