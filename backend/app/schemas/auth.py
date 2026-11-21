"""Pydantic v2 schemas for authentication request and response DTOs."""

import re
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.security import enforce_password_strength


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------


class RegisterRequest(BaseModel):
    """Customer self-registration payload."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        enforce_password_strength(v)
        return v

    @field_validator("full_name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Full name must not be blank")
        return v.strip()

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.strip()
        if not re.match(r"^\+?[1-9]\d{6,14}$", v):
            raise ValueError("Phone must be a valid international number (e.g. +1234567890)")
        return v

    model_config = {
        "extra": "ignore",
        "json_schema_extra": {"example": {
            "email": "customer@example.com",
            "password": "SecureP@ss1",
            "full_name": "Alice Customer",
            "phone": "+1234567890",
        }},
    }


class LoginRequest(BaseModel):
    """Login payload (email + password)."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    model_config = {"json_schema_extra": {"example": {
        "email": "customer@example.com",
        "password": "SecureP@ss1",
    }}}


class RefreshRequest(BaseModel):
    """Refresh-token rotation payload."""

    refresh_token: str = Field(min_length=64, max_length=64)


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------


class TokenResponse(BaseModel):
    """Returned on successful login or token refresh."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds until access token expires


class UserResponse(BaseModel):
    """Public profile of the authenticated user."""

    id: str
    email: str
    full_name: str
    phone: Optional[str]
    role: str
    status: str

    model_config = {"from_attributes": True}


class RegisterResponse(BaseModel):
    """Returned on successful registration (no tokens — user must log in)."""

    message: str = "Registration successful. Please log in."
    user: UserResponse


class LogoutResponse(BaseModel):
    message: str = "Logged out successfully"
