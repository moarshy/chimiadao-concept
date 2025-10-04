"""User model for authentication and authorization."""

from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field, Column, String
import uuid


class UserBase(SQLModel):
    """Base user fields."""
    email: str = Field(index=True, unique=True)
    username: str = Field(index=True, unique=True)
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    is_active: bool = Field(default=True)
    is_verified: bool = Field(default=False)


class User(UserBase, table=True):
    """User database model."""
    __tablename__ = "users"

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False
    )
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None

    # Profile information
    bio: Optional[str] = None
    institution: Optional[str] = None
    research_interests: Optional[str] = None

    # Account status
    email_verified_at: Optional[datetime] = None
    password_reset_token: Optional[str] = None
    password_reset_expires: Optional[datetime] = None


class UserCreate(UserBase):
    """User creation schema."""
    password: str


class UserUpdate(SQLModel):
    """User update schema."""
    email: Optional[str] = None
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    bio: Optional[str] = None
    institution: Optional[str] = None
    research_interests: Optional[str] = None


class UserRead(UserBase):
    """User read schema (public information)."""
    id: uuid.UUID
    created_at: datetime
    last_login: Optional[datetime] = None
    bio: Optional[str] = None
    institution: Optional[str] = None
    research_interests: Optional[str] = None


class UserInDB(UserRead):
    """User schema with private information."""
    hashed_password: str
    updated_at: datetime
    email_verified_at: Optional[datetime] = None