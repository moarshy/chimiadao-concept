"""Chemical reaction model for reaction validation and storage."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from sqlmodel import SQLModel, Field, Column, JSON
import uuid


class ReactionStatus(str, Enum):
    """Reaction validation status."""
    PENDING = "pending"
    PROCESSING = "processing"
    VALIDATED = "validated"
    FAILED = "failed"
    BLOCKCHAIN_PENDING = "blockchain_pending"
    BLOCKCHAIN_CONFIRMED = "blockchain_confirmed"
    BLOCKCHAIN_FAILED = "blockchain_failed"


class ReactionType(str, Enum):
    """Types of chemical reactions."""
    SYNTHESIS = "synthesis"
    SUBSTITUTION = "substitution"
    ELIMINATION = "elimination"
    ADDITION = "addition"
    OXIDATION = "oxidation"
    REDUCTION = "reduction"
    REARRANGEMENT = "rearrangement"
    OTHER = "other"


class ChemicalReactionBase(SQLModel):
    """Base chemical reaction fields."""
    name: Optional[str] = None
    description: Optional[str] = None
    reaction_type: ReactionType = ReactionType.OTHER


class ChemicalReaction(ChemicalReactionBase, table=True):
    """Chemical reaction database model."""
    __tablename__ = "chemical_reactions"

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # User who submitted this reaction
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)

    # Reaction status and progress
    status: ReactionStatus = Field(default=ReactionStatus.PENDING, index=True)
    status_message: Optional[str] = None

    # Reactants and products (list of molecule IDs)
    reactant_ids: List[str] = Field(default=[], sa_column=Column(JSON))
    product_ids: List[str] = Field(default=[], sa_column=Column(JSON))
    catalyst_ids: List[str] = Field(default=[], sa_column=Column(JSON))

    # Reaction conditions
    temperature: Optional[float] = None  # Celsius
    pressure: Optional[float] = None  # atm
    solvent: Optional[str] = None
    ph: Optional[float] = None
    reaction_time: Optional[float] = None  # hours
    conditions_details: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))

    # Validation results
    mol_adt_validation: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    plutus_validation: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    validation_errors: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))

    # Blockchain and IPFS data
    ipfs_hash: Optional[str] = Field(index=True)
    ipfs_pinned: bool = Field(default=False)
    transaction_hash: Optional[str] = Field(index=True)
    cardano_metadata: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))

    # Additional metadata
    yield_percentage: Optional[float] = None
    selectivity: Optional[float] = None
    conversion: Optional[float] = None
    notes: Optional[str] = None


class ChemicalReactionCreate(ChemicalReactionBase):
    """Chemical reaction creation schema."""
    reactant_smiles: List[str]
    product_smiles: List[str]
    catalyst_smiles: List[str] = []
    temperature: Optional[float] = None
    pressure: Optional[float] = None
    solvent: Optional[str] = None
    ph: Optional[float] = None
    reaction_time: Optional[float] = None
    conditions_details: Optional[Dict[str, Any]] = None
    yield_percentage: Optional[float] = None
    selectivity: Optional[float] = None
    conversion: Optional[float] = None
    notes: Optional[str] = None


class ChemicalReactionUpdate(SQLModel):
    """Chemical reaction update schema."""
    name: Optional[str] = None
    description: Optional[str] = None
    reaction_type: Optional[ReactionType] = None
    temperature: Optional[float] = None
    pressure: Optional[float] = None
    solvent: Optional[str] = None
    ph: Optional[float] = None
    reaction_time: Optional[float] = None
    conditions_details: Optional[Dict[str, Any]] = None
    yield_percentage: Optional[float] = None
    selectivity: Optional[float] = None
    conversion: Optional[float] = None
    notes: Optional[str] = None


class ChemicalReactionRead(ChemicalReactionBase):
    """Chemical reaction read schema."""
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    user_id: uuid.UUID
    status: ReactionStatus
    status_message: Optional[str] = None

    reactant_ids: List[str]
    product_ids: List[str]
    catalyst_ids: List[str]

    temperature: Optional[float] = None
    pressure: Optional[float] = None
    solvent: Optional[str] = None
    ph: Optional[float] = None
    reaction_time: Optional[float] = None
    conditions_details: Optional[Dict[str, Any]] = None

    yield_percentage: Optional[float] = None
    selectivity: Optional[float] = None
    conversion: Optional[float] = None
    notes: Optional[str] = None

    ipfs_hash: Optional[str] = None
    transaction_hash: Optional[str] = None


class ReactionValidationRequest(SQLModel):
    """Reaction validation request schema."""
    name: Optional[str] = None
    description: Optional[str] = None
    reaction_type: ReactionType = ReactionType.OTHER
    reactant_smiles: List[str]
    product_smiles: List[str]
    catalyst_smiles: List[str] = []
    temperature: Optional[float] = None
    pressure: Optional[float] = None
    solvent: Optional[str] = None
    ph: Optional[float] = None
    reaction_time: Optional[float] = None
    validate_feasibility: bool = True
    store_on_blockchain: bool = True


class ReactionValidationResponse(SQLModel):
    """Reaction validation response schema."""
    reaction_id: uuid.UUID
    is_valid: bool
    status: ReactionStatus
    mol_adt_result: Optional[Dict[str, Any]] = None
    plutus_result: Optional[Dict[str, Any]] = None
    errors: Optional[Dict[str, Any]] = None
    ipfs_hash: Optional[str] = None
    estimated_completion_time: Optional[int] = None  # seconds