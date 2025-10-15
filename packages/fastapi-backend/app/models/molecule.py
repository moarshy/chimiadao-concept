"""Molecule model for chemical structure representation."""

from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlmodel import SQLModel, Field, Column, JSON
import uuid


class MoleculeBase(SQLModel):
    """Base molecule fields."""
    name: Optional[str] = None
    smiles: str = Field(index=True)
    molecular_formula: Optional[str] = Field(index=True)
    molecular_weight: Optional[float] = None
    inchi: Optional[str] = None
    inchi_key: Optional[str] = Field(index=True)


class Molecule(MoleculeBase, table=True):
    """Molecule database model."""
    __tablename__ = "molecules"

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # User who created this molecule
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)

    # Chemical properties (from mol-adt service)
    properties: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))

    # Validation status
    is_valid: bool = Field(default=False)
    validation_errors: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))

    # IPFS storage
    ipfs_hash: Optional[str] = Field(index=True)
    ipfs_pinned: bool = Field(default=False)

    # Molecular structure data
    sdf_data: Optional[str] = None  # Structure-data file format
    mol_block: Optional[str] = None  # MOL file format


class MoleculeCreate(MoleculeBase):
    """Molecule creation schema."""
    sdf_data: Optional[str] = None
    mol_block: Optional[str] = None


class MoleculeUpdate(SQLModel):
    """Molecule update schema."""
    name: Optional[str] = None
    smiles: Optional[str] = None
    molecular_formula: Optional[str] = None
    molecular_weight: Optional[float] = None
    inchi: Optional[str] = None
    inchi_key: Optional[str] = None
    sdf_data: Optional[str] = None
    mol_block: Optional[str] = None


class MoleculeRead(MoleculeBase):
    """Molecule read schema."""
    id: uuid.UUID
    created_at: datetime
    user_id: uuid.UUID
    properties: Optional[Dict[str, Any]] = None
    is_valid: bool
    validation_errors: Optional[Dict[str, Any]] = None
    ipfs_hash: Optional[str] = None


class MoleculeValidation(SQLModel):
    """Molecule validation request schema."""
    smiles: str
    validate_structure: bool = True
    calculate_properties: bool = True


class MoleculeValidationResult(SQLModel):
    """Molecule validation response schema."""
    is_valid: bool
    errors: Optional[List[Dict[str, Any]]] = None
    properties: Optional[Dict[str, Any]] = None
    molecular_formula: Optional[str] = None
    molecular_weight: Optional[float] = None
    inchi: Optional[str] = None
    inchi_key: Optional[str] = None