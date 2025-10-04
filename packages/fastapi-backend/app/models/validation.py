"""Validation result model for tracking validation history."""

from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from sqlmodel import SQLModel, Field, Column, JSON
import uuid


class ValidationType(str, Enum):
    """Types of validation operations."""
    MOLECULE_STRUCTURE = "molecule_structure"
    MOLECULE_PROPERTIES = "molecule_properties"
    REACTION_FEASIBILITY = "reaction_feasibility"
    BLOCKCHAIN_CONSTRAINTS = "blockchain_constraints"
    FULL_REACTION = "full_reaction"


class ValidationStatus(str, Enum):
    """Validation operation status."""
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"


class ValidationService(str, Enum):
    """Services that can perform validation."""
    MOL_ADT = "mol_adt"
    PLUTUS_VALIDATOR = "plutus_validator"
    INTERNAL = "internal"


class ValidationResultBase(SQLModel):
    """Base validation result fields."""
    validation_type: ValidationType
    service: ValidationService
    status: ValidationStatus


class ValidationResult(ValidationResultBase, table=True):
    """Validation result database model."""
    __tablename__ = "validation_results"

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

    # Associated entities
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    molecule_id: Optional[uuid.UUID] = Field(foreign_key="molecules.id", index=True, default=None)
    reaction_id: Optional[uuid.UUID] = Field(foreign_key="chemical_reactions.id", index=True, default=None)

    # Validation details
    request_data: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    response_data: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))

    # Performance metrics
    duration_ms: Optional[int] = None
    service_url: Optional[str] = None
    retry_count: int = Field(default=0)

    # Correlation tracking
    correlation_id: Optional[str] = Field(index=True)
    parent_validation_id: Optional[uuid.UUID] = Field(default=None)


class ValidationResultCreate(ValidationResultBase):
    """Validation result creation schema."""
    molecule_id: Optional[uuid.UUID] = None
    reaction_id: Optional[uuid.UUID] = None
    request_data: Optional[Dict[str, Any]] = None
    correlation_id: Optional[str] = None
    parent_validation_id: Optional[uuid.UUID] = None


class ValidationResultUpdate(SQLModel):
    """Validation result update schema."""
    status: Optional[ValidationStatus] = None
    response_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None
    duration_ms: Optional[int] = None
    retry_count: Optional[int] = None
    completed_at: Optional[datetime] = None


class ValidationResultRead(ValidationResultBase):
    """Validation result read schema."""
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None

    user_id: uuid.UUID
    molecule_id: Optional[uuid.UUID] = None
    reaction_id: Optional[uuid.UUID] = None

    request_data: Optional[Dict[str, Any]] = None
    response_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None

    duration_ms: Optional[int] = None
    service_url: Optional[str] = None
    retry_count: int

    correlation_id: Optional[str] = None


class ValidationSummary(SQLModel):
    """Validation summary for dashboard display."""
    total_validations: int
    successful_validations: int
    failed_validations: int
    pending_validations: int
    average_duration_ms: Optional[float] = None
    success_rate: float

    # By validation type
    molecule_validations: int
    reaction_validations: int

    # By service
    mol_adt_validations: int
    plutus_validations: int