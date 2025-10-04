"""Authentication-related Pydantic models."""

from datetime import datetime
from typing import Optional
import uuid
from pydantic import BaseModel, EmailStr, Field, validator
import re

from app.config import settings


class UserRegistration(BaseModel):
    """User registration request model."""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=settings.password_min_length, description="User password")
    confirm_password: str = Field(..., description="Password confirmation")
    full_name: str = Field(..., min_length=1, max_length=100, description="User's full name")
    organization: Optional[str] = Field(None, max_length=200, description="User's organization")
    research_interests: Optional[str] = Field(None, max_length=500, description="Research interests")

    @validator('confirm_password')
    def passwords_match(cls, v, values, **kwargs):
        if 'password' in values and v != values['password']:
            raise ValueError('Passwords do not match')
        return v

    @validator('full_name')
    def validate_full_name(cls, v):
        if not v.strip():
            raise ValueError('Full name cannot be empty')
        # Check for reasonable name format (allow letters, spaces, hyphens, apostrophes)
        if not re.match(r"^[a-zA-Z\s\-'\.]+$", v):
            raise ValueError('Full name contains invalid characters')
        return v.strip()

    @validator('email')
    def validate_email_format(cls, v):
        # Additional email validation beyond EmailStr
        if len(v) > 254:  # RFC 5321 limit
            raise ValueError('Email address too long')
        return v.lower()


class UserLogin(BaseModel):
    """User login request model."""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., description="User password")
    remember_me: bool = Field(default=False, description="Whether to issue long-lived refresh token")


class TokenResponse(BaseModel):
    """Authentication token response model."""

    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Token expiry time in seconds")
    user_id: uuid.UUID = Field(..., description="Authenticated user ID")


class TokenRefresh(BaseModel):
    """Token refresh request model."""

    refresh_token: str = Field(..., description="Valid refresh token")


class PasswordReset(BaseModel):
    """Password reset request model."""

    email: EmailStr = Field(..., description="User email address")


class PasswordResetConfirm(BaseModel):
    """Password reset confirmation model."""

    token: str = Field(..., description="Password reset token")
    new_password: str = Field(..., min_length=settings.password_min_length, description="New password")
    confirm_password: str = Field(..., description="Password confirmation")

    @validator('confirm_password')
    def passwords_match(cls, v, values, **kwargs):
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v


class EmailVerification(BaseModel):
    """Email verification model."""

    token: str = Field(..., description="Email verification token")


class ChangePassword(BaseModel):
    """Change password request model."""

    current_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=settings.password_min_length, description="New password")
    confirm_password: str = Field(..., description="Password confirmation")

    @validator('confirm_password')
    def passwords_match(cls, v, values, **kwargs):
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v


class UserProfile(BaseModel):
    """User profile response model."""

    id: uuid.UUID
    email: str
    full_name: str
    organization: Optional[str]
    research_interests: Optional[str]
    is_active: bool
    is_verified: bool
    is_admin: bool
    created_at: datetime
    updated_at: datetime
    last_login: Optional[datetime]


class UpdateProfile(BaseModel):
    """Update user profile request model."""

    full_name: Optional[str] = Field(None, min_length=1, max_length=100, description="User's full name")
    organization: Optional[str] = Field(None, max_length=200, description="User's organization")
    research_interests: Optional[str] = Field(None, max_length=500, description="Research interests")

    @validator('full_name')
    def validate_full_name(cls, v):
        if v is not None:
            if not v.strip():
                raise ValueError('Full name cannot be empty')
            if not re.match(r"^[a-zA-Z\s\-'\.]+$", v):
                raise ValueError('Full name contains invalid characters')
            return v.strip()
        return v


class UserStats(BaseModel):
    """User statistics model."""

    total_reactions: int = Field(..., description="Total number of reactions submitted")
    validated_reactions: int = Field(..., description="Number of successfully validated reactions")
    pending_reactions: int = Field(..., description="Number of reactions pending validation")
    failed_reactions: int = Field(..., description="Number of failed reaction validations")
    molecules_analyzed: int = Field(..., description="Number of unique molecules analyzed")
    ipfs_uploads: int = Field(..., description="Number of IPFS uploads")
    last_activity: Optional[datetime] = Field(..., description="Last activity timestamp")
    account_age_days: int = Field(..., description="Account age in days")


class AuthResponse(BaseModel):
    """Generic authentication response."""

    message: str = Field(..., description="Response message")
    success: bool = Field(..., description="Whether the operation succeeded")
    user_id: Optional[uuid.UUID] = Field(None, description="User ID if applicable")


class PasswordRequirements(BaseModel):
    """Password requirements model."""

    min_length: int = Field(..., description="Minimum password length")
    require_uppercase: bool = Field(..., description="Require uppercase letters")
    require_lowercase: bool = Field(..., description="Require lowercase letters")
    require_numbers: bool = Field(..., description="Require numbers")
    require_special_chars: bool = Field(..., description="Require special characters")
    description: str = Field(..., description="Human-readable requirements description")


class LoginAttempt(BaseModel):
    """Login attempt tracking model."""

    email: str
    ip_address: Optional[str]
    user_agent: Optional[str]
    success: bool
    timestamp: datetime
    failure_reason: Optional[str]